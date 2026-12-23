"""Tenant-scoped enterprise document indexing, hybrid retrieval and reviewed knowledge relations."""
from __future__ import annotations
import hashlib, json, unicodedata
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from accessibility import authenticated_subject
from enterprise_connectors import _connection, _member, _pool, retrieve_connection_content

router=APIRouter(prefix="/v1/enterprise-knowledge",tags=["enterprise-knowledge"])

class IndexDocument(BaseModel):
    model_config=ConfigDict(extra="forbid")
    connection_id:UUID
    resource_id:str=Field(min_length=1,max_length=1000)

class RelationInput(BaseModel):
    model_config=ConfigDict(extra="forbid")
    subject_name:str=Field(min_length=2,max_length=200)
    subject_type:str=Field(pattern=r"^[a-z][a-z0-9_]{1,39}$")
    predicate:str=Field(pattern=r"^[a-z][a-z0-9_]{1,79}$")
    object_name:str=Field(min_length=2,max_length=200)
    object_type:str=Field(pattern=r"^[a-z][a-z0-9_]{1,39}$")
    evidence_excerpt:str=Field(min_length=20,max_length=2000)
    confidence:float=Field(ge=0,le=1)

def _normalise(value:str)->str:
    return " ".join(unicodedata.normalize("NFKC",value).casefold().split())

def _extract(payload:dict)->tuple[str,str,str|None]:
    resource=payload.get("resource") or {}
    title=resource.get("name") or resource.get("title") or resource.get("id") or "Untitled resource"
    content=payload.get("content")
    if content is None and payload.get("content_blocks") is not None:
        content="\n".join(x.get("text","") for x in payload["content_blocks"] if isinstance(x,dict))
    if not isinstance(content,str) or len(content.strip())<40:
        raise HTTPException(422,detail={"code":"resource_has_no_indexable_text","message":"The selected resource did not return sufficient text content."})
    if len(content)>100000: content=content[:100000]
    url=resource.get("webViewLink") or resource.get("web_url") or resource.get("html_url")
    return str(title)[:500],content,url

@router.post("/organisations/{org_id}/documents/index",status_code=202)
async def index_document(org_id:str,payload:IndexDocument,request:Request,subject:str=Depends(authenticated_subject)):
    pool=_pool(request)
    async with pool.acquire() as conn:
        await _member(conn,org_id,subject,True)
    provider,_=await _connection(pool,org_id,str(payload.connection_id),subject)
    result=await retrieve_connection_content(org_id,str(payload.connection_id),request,payload.resource_id,subject)
    title,content,url=_extract(result)
    digest=hashlib.sha256(content.encode("utf-8")).hexdigest()
    async with pool.acquire() as conn:
        row=await conn.fetchrow("""INSERT INTO oriom7_enterprise_knowledge_documents
          (org_id,connection_id,provider,resource_id,title,canonical_url,content_text,content_hash,permission_snapshot,indexed_by)
          VALUES($1::uuid,$2::uuid,$3,$4,$5,$6,$7,$8,$9::jsonb,$10)
          ON CONFLICT(org_id,connection_id,resource_id) DO UPDATE SET title=EXCLUDED.title,canonical_url=EXCLUDED.canonical_url,
          content_text=EXCLUDED.content_text,content_hash=EXCLUDED.content_hash,permission_snapshot=EXCLUDED.permission_snapshot,
          indexed_by=EXCLUDED.indexed_by,indexed_at=NOW(),updated_at=NOW()
          RETURNING document_id::text""",org_id,str(payload.connection_id),provider,payload.resource_id,title,url,content,digest,
          json.dumps({"provider":provider,"connection_id":str(payload.connection_id),"indexed_via":"explicit_user_request"}),subject)
    embedder=getattr(request.app.state,"embedding_provider",None)
    embedded=False
    async with pool.acquire() as conn:
        await conn.execute("DELETE FROM oriom7_enterprise_knowledge_embeddings WHERE document_id=$1::uuid AND content_hash<>$2",row["document_id"],digest)
    if embedder is not None:
        try:
            vector=(await embedder.embed([(title+"\n"+content)[:12000]]))[0]
            literal="["+",".join(f"{v:.8f}" for v in vector)+"]"
            async with pool.acquire() as conn:
                await conn.execute("""INSERT INTO oriom7_enterprise_knowledge_embeddings(document_id,embedding_model,embedding,content_hash)
                  VALUES($1::uuid,$2,$3::vector,$4) ON CONFLICT(document_id) DO UPDATE SET embedding_model=EXCLUDED.embedding_model,
                  embedding=EXCLUDED.embedding,content_hash=EXCLUDED.content_hash,embedded_at=NOW()""",row["document_id"],embedder.model,literal,digest)
            embedded=True
        except Exception:
            embedded=False
    return {"document_id":row["document_id"],"provider":provider,"title":title,"content_hash":digest,
            "characters_indexed":len(content),"semantic_embedding_created":embedded,
            "note":"Content is tenant-isolated and searchable only by active organisation members. Re-indexing is explicit; no background sync is implied."}

@router.get("/organisations/{org_id}/search")
async def search_knowledge(org_id:str,request:Request,q:str=Query(min_length=2,max_length=1000),
                           limit:int=Query(default=10,ge=1,le=50),mode:str=Query(default="hybrid",pattern="^(lexical|semantic|hybrid)$"),
                           subject:str=Depends(authenticated_subject)):
    pool=_pool(request)
    async with pool.acquire() as conn:
        await _member(conn,org_id,subject)
    lexical=[]
    async with pool.acquire() as conn:
        if mode in {"lexical","hybrid"}:
            rows=await conn.fetch("""SELECT document_id::text,title,canonical_url,provider,connection_id::text,
              ts_headline('simple',content_text,websearch_to_tsquery('simple',$2),'MaxFragments=2,MaxWords=40,MinWords=10') AS snippet,
              ts_rank(search_vector,websearch_to_tsquery('simple',$2)) AS score,indexed_at
              FROM oriom7_enterprise_knowledge_documents WHERE org_id=$1::uuid
              AND search_vector @@ websearch_to_tsquery('simple',$2) AND EXISTS(SELECT 1 FROM oriom7_external_connections c WHERE c.connection_id=oriom7_enterprise_knowledge_documents.connection_id AND c.org_id=oriom7_enterprise_knowledge_documents.org_id AND c.status='active') ORDER BY score DESC,indexed_at DESC LIMIT $3""",org_id,q,limit)
            lexical=[{"id":r["document_id"],"title":r["title"],"url":r["canonical_url"],"provider":r["provider"],
                      "connection_id":r["connection_id"],"snippet":r["snippet"],"score":float(r["score"]),"retrieval":"lexical"} for r in rows]
    semantic=[]
    embedder=getattr(request.app.state,"embedding_provider",None)
    if mode in {"semantic","hybrid"} and embedder is not None:
        try:
            vector=(await embedder.embed([q]))[0]; literal="["+",".join(f"{v:.8f}" for v in vector)+"]"
            async with pool.acquire() as conn:
                rows=await conn.fetch("""SELECT d.document_id::text,d.title,d.canonical_url,d.provider,d.connection_id::text,
                  left(d.content_text,1200) AS snippet,1-(e.embedding <=> $2::vector) AS score,d.indexed_at
                  FROM oriom7_enterprise_knowledge_embeddings e JOIN oriom7_enterprise_knowledge_documents d USING(document_id)
                  WHERE d.org_id=$1::uuid AND e.embedding_model=$3 AND EXISTS(SELECT 1 FROM oriom7_external_connections c WHERE c.connection_id=d.connection_id AND c.org_id=d.org_id AND c.status='active') ORDER BY e.embedding <=> $2::vector LIMIT $4""",org_id,literal,embedder.model,limit)
            semantic=[{"id":r["document_id"],"title":r["title"],"url":r["canonical_url"],"provider":r["provider"],
                       "connection_id":r["connection_id"],"snippet":r["snippet"],"score":float(r["score"]),"retrieval":"semantic"} for r in rows]
        except Exception:
            semantic=[]
    if mode=="semantic" and embedder is None:
        raise HTTPException(503,detail={"code":"semantic_embeddings_not_configured"})
    merged={}
    for group in (lexical,semantic):
        for rank,item in enumerate(group,1):
            merged[item["id"]]=({**item,"score":1/(60+rank)} if item["id"] not in merged else
                                {**merged[item["id"]],"score":merged[item["id"]]["score"]+1/(60+rank),"retrieval":"hybrid"})
    results=sorted(merged.values(),key=lambda x:x["score"],reverse=True)[:limit]
    return {"query":q,"mode":mode,"status":"completed" if results else "no_results","results":results,
            "semantic_available":embedder is not None,"tenant_scoped":True}

@router.post("/organisations/{org_id}/documents/{document_id}/relations",status_code=202)
async def submit_relation(org_id:str,document_id:UUID,payload:RelationInput,request:Request,subject:str=Depends(authenticated_subject)):
    pool=_pool(request)
    async with pool.acquire() as conn:
        await _member(conn,org_id,subject,True)
        async with conn.transaction():
            doc=await conn.fetchrow("SELECT document_id,content_text FROM oriom7_enterprise_knowledge_documents WHERE org_id=$1::uuid AND document_id=$2",org_id,document_id)
            if not doc: raise HTTPException(404,detail={"code":"enterprise_document_not_found"})
            if _normalise(payload.evidence_excerpt) not in _normalise(doc["content_text"]):
                raise HTTPException(422,detail={"code":"evidence_excerpt_not_found_in_document"})
            ids=[]
            for name,kind in ((payload.subject_name,payload.subject_type),(payload.object_name,payload.object_type)):
                row=await conn.fetchrow("""INSERT INTO oriom7_enterprise_knowledge_entities(org_id,entity_type,canonical_name,normalised_name)
                  VALUES($1::uuid,$2,$3,$4) ON CONFLICT(org_id,entity_type,normalised_name) DO UPDATE SET canonical_name=EXCLUDED.canonical_name
                  RETURNING entity_id::text""",org_id,kind,name,_normalise(name))
                ids.append(row["entity_id"])
            if ids[0]==ids[1]: raise HTTPException(422,detail={"code":"self_relation_not_allowed"})
            row=await conn.fetchrow("""INSERT INTO oriom7_enterprise_knowledge_relations(org_id,subject_id,predicate,object_id,document_id,evidence_excerpt,confidence,submitted_by)
              VALUES($1::uuid,$2::uuid,$3,$4::uuid,$5::uuid,$6,$7,$8) RETURNING relation_id::text""",
              org_id,ids[0],payload.predicate,ids[1],str(document_id),payload.evidence_excerpt,payload.confidence,subject)
    return {"relation_id":row["relation_id"],"status":"pending_review","graph_visibility":"hidden_until_accepted"}

@router.get("/organisations/{org_id}/review-queue")
async def review_queue(org_id:str,request:Request,limit:int=Query(default=50,ge=1,le=100),subject:str=Depends(authenticated_subject)):
    pool=_pool(request)
    async with pool.acquire() as conn:
        role=await _member(conn,org_id,subject)
        if role not in {"owner","admin"}: raise HTTPException(403,detail={"code":"organisation_admin_required"})
        rows=await conn.fetch("""SELECT r.relation_id::text,r.predicate,r.evidence_excerpt,r.confidence,r.created_at,
          s.canonical_name AS subject_name,s.entity_type AS subject_type,o.canonical_name AS object_name,o.entity_type AS object_type,
          d.title AS evidence_title,d.canonical_url,d.provider FROM oriom7_enterprise_knowledge_relations r
          JOIN oriom7_enterprise_knowledge_entities s ON s.entity_id=r.subject_id JOIN oriom7_enterprise_knowledge_entities o ON o.entity_id=r.object_id
          JOIN oriom7_enterprise_knowledge_documents d ON d.document_id=r.document_id
          WHERE r.org_id=$1::uuid AND r.status='pending_review' ORDER BY r.created_at LIMIT $2""",org_id,limit)
    return {"pending":[dict(r) for r in rows]}

@router.post("/organisations/{org_id}/relations/{relation_id}/review")
async def review_relation(org_id:str,relation_id:UUID,request:Request,decision:str=Query(pattern="^(accept|reject)$"),subject:str=Depends(authenticated_subject)):
    pool=_pool(request)
    async with pool.acquire() as conn:
        role=await _member(conn,org_id,subject)
        if role not in {"owner","admin"}: raise HTTPException(403,detail={"code":"organisation_admin_required"})
        row=await conn.fetchrow("""UPDATE oriom7_enterprise_knowledge_relations SET status=$3,reviewed_by=$4,reviewed_at=NOW()
          WHERE org_id=$1::uuid AND relation_id=$2 AND status='pending_review' RETURNING relation_id::text,status""",
          org_id,relation_id,"accepted" if decision=="accept" else "rejected",subject)
    if not row: raise HTTPException(404,detail={"code":"pending_relation_not_found"})
    return dict(row)
@router.get("/organisations/{org_id}/entities/{entity_id}")
async def get_enterprise_entity(org_id:str,entity_id:UUID,request:Request,
                                limit:int=Query(default=50,ge=1,le=200),subject:str=Depends(authenticated_subject)):
    pool=_pool(request)
    async with pool.acquire() as conn:
        await _member(conn,org_id,subject)
        entity=await conn.fetchrow("SELECT entity_id::text,entity_type,canonical_name FROM oriom7_enterprise_knowledge_entities WHERE org_id=$1::uuid AND entity_id=$2",org_id,entity_id)
        if not entity: raise HTTPException(404,detail={"code":"enterprise_entity_not_found"})
        rows=await conn.fetch("""SELECT r.relation_id::text,r.predicate,r.evidence_excerpt,r.confidence,
          s.canonical_name AS subject_name,s.entity_type AS subject_type,o.canonical_name AS object_name,o.entity_type AS object_type,
          d.document_id::text,d.title,d.canonical_url,d.provider,d.indexed_at
          FROM oriom7_enterprise_knowledge_relations r
          JOIN oriom7_enterprise_knowledge_entities s ON s.entity_id=r.subject_id
          JOIN oriom7_enterprise_knowledge_entities o ON o.entity_id=r.object_id
          JOIN oriom7_enterprise_knowledge_documents d ON d.document_id=r.document_id
          WHERE r.org_id=$1::uuid AND r.status='accepted' AND (r.subject_id=$2 OR r.object_id=$2) AND EXISTS(SELECT 1 FROM oriom7_external_connections c WHERE c.connection_id=d.connection_id AND c.org_id=d.org_id AND c.status='active')
          ORDER BY r.confidence DESC,r.created_at DESC LIMIT $3""",org_id,entity_id,limit)
    return {"entity":dict(entity),"relations":[dict(row) for row in rows],"only_reviewed_facts":True}
