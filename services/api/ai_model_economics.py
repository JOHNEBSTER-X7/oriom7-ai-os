"""Tenant-scoped AI model provider catalogue and economics usage ledger."""
from __future__ import annotations
from datetime import datetime
from decimal import Decimal
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, model_validator
from accessibility import authenticated_subject

router = APIRouter(prefix="/v1/ai-economics", tags=["AI Model Economics"])

# Catalogue records distinguish model creators from the platforms that host/route inference.
PROVIDERS = [
("openai","OpenAI","model_owner"),("anthropic","Anthropic","model_owner"),("google_ai","Google AI / Gemini","model_owner"),
("google_vertex","Google Vertex AI","cloud_marketplace"),("azure_ai_foundry","Microsoft Azure AI Foundry","cloud_marketplace"),
("azure_openai","Azure OpenAI","cloud_marketplace"),("aws_bedrock","Amazon Bedrock","cloud_marketplace"),
("amazon_nova","Amazon Nova","model_owner"),("mistral","Mistral AI","model_owner"),("cohere","Cohere","model_owner"),
("xai","xAI","model_owner"),("deepseek","DeepSeek","model_owner"),("meta","Meta AI / Llama","model_owner"),
("nvidia","NVIDIA","model_owner"),("alibaba_qwen","Alibaba Cloud / Qwen","model_owner"),("moonshot","Moonshot AI / Kimi","model_owner"),
("zai","Z.AI / Zhipu GLM","model_owner"),("minimax","MiniMax","model_owner"),("baidu","Baidu / ERNIE","model_owner"),
("bytedance","ByteDance / Doubao","model_owner"),("tencent","Tencent Hunyuan","model_owner"),("stepfun","StepFun","model_owner"),
("01ai","01.AI / Yi","model_owner"),("ai21","AI21 Labs","model_owner"),("writer","Writer","model_owner"),
("perplexity","Perplexity AI","specialist"),("huggingface","Hugging Face","gateway"),("together_ai","Together AI","inference_host"),
("fireworks_ai","Fireworks AI","inference_host"),("groq","Groq","inference_host"),("cerebras","Cerebras","inference_host"),
("deepinfra","DeepInfra","inference_host"),("replicate","Replicate","inference_host"),("fal_ai","fal.ai","inference_host"),
("baseten","Baseten","inference_host"),("novita_ai","Novita AI","inference_host"),("nebius","Nebius AI","inference_host"),
("parasail","Parasail","inference_host"),("friendli_ai","FriendliAI","inference_host"),("modal","Modal","inference_host"),
("runpod","RunPod","inference_host"),("vast_ai","Vast.ai","inference_host"),("cloudflare_workers_ai","Cloudflare Workers AI","inference_host"),
("nvidia_nim","NVIDIA NIM","inference_host"),("openrouter","OpenRouter","gateway"),("vercel_ai_gateway","Vercel AI Gateway","gateway"),
("portkey","Portkey","gateway"),("litellm","LiteLLM","gateway"),("langdb","LangDB","gateway"),
("ollama","Ollama","self_hosted"),("vllm","vLLM","self_hosted"),("sglang","SGLang","self_hosted"),
("llamacpp","llama.cpp","self_hosted"),("localai","LocalAI","self_hosted"),("lmstudio","LM Studio","self_hosted"),
("elevenlabs","ElevenLabs","specialist"),("deepgram","Deepgram","specialist"),("assemblyai","AssemblyAI","specialist"),
("cartesia","Cartesia","specialist"),("fish_audio","Fish Audio","specialist"),("sarvam","Sarvam AI","specialist"),
("upstage","Upstage","specialist"),("black_forest_labs","Black Forest Labs","specialist"),("stability_ai","Stability AI","specialist"),
("runway","Runway","specialist"),("luma_ai","Luma AI","specialist"),("kling_ai","Kling AI","specialist"),
("recraft","Recraft","specialist"),("ideogram","Ideogram","specialist"),("bria","Bria","specialist"),
("heygen","HeyGen","specialist"),("suno","Suno","specialist"),("udio","Udio","specialist"),
("exa","Exa","specialist"),("parallel_ai","Parallel AI","specialist"),("voyage_ai","Voyage AI","specialist"),
("mixedbread","Mixedbread","specialist"),("jina_ai","Jina AI","specialist"),("mem0","Mem0","specialist"),
("zilliz","Zilliz / Milvus","specialist"),("pinecone","Pinecone","specialist"),("weaviate","Weaviate","specialist")
]

class ProviderEnable(BaseModel):
    model_config=ConfigDict(extra="forbid")
    provider_key:str=Field(min_length=2,max_length=80,pattern="^[a-z0-9_]+$")
    provider_type:Literal["model_owner","inference_host","cloud_marketplace","self_hosted","gateway","specialist"]
    billing_currency:str=Field(default="USD",pattern="^[A-Z]{3}$")
    notes:str|None=Field(default=None,max_length=1000)

class UsageCreate(BaseModel):
    model_config=ConfigDict(extra="forbid")
    provider_key:str=Field(min_length=2,max_length=80,pattern="^[a-z0-9_]+$")
    model_owner:str|None=Field(default=None,max_length=120)
    model_id:str=Field(min_length=1,max_length=200)
    task_type:str=Field(default="text",pattern="^(text|embedding|image|audio|video|rerank|agent|other)$")
    request_count:int=Field(default=1,ge=0,le=10**12)
    successful_requests:int=Field(default=0,ge=0,le=10**12)
    input_tokens:int=Field(default=0,ge=0,le=10**15)
    output_tokens:int=Field(default=0,ge=0,le=10**15)
    cached_input_tokens:int=Field(default=0,ge=0,le=10**15)
    image_units:Decimal=Field(default=Decimal("0"),ge=0,max_digits=24,decimal_places=6)
    audio_seconds:Decimal=Field(default=Decimal("0"),ge=0,max_digits=24,decimal_places=6)
    video_seconds:Decimal=Field(default=Decimal("0"),ge=0,max_digits=24,decimal_places=6)
    latency_ms:int|None=Field(default=None,ge=0)
    cost_microusd:int=Field(default=0,ge=0,le=10**15)
    cost_source:Literal["estimated","provider_reported","invoice_import","manual","unpriced"]="estimated"
    occurred_at:datetime|None=None

    @model_validator(mode="after")
    def validate_success_count(self):
        if self.successful_requests > self.request_count:
            raise ValueError("successful_requests cannot exceed request_count")
        return self

def _pool(request:Request):
    pool=getattr(request.app.state,"database_pool",None)
    if pool is None: raise HTTPException(503,detail={"code":"database_not_configured"})
    return pool

async def _membership(c,org_id:str,subject:str,write:bool=False):
    row=await c.fetchrow("SELECT role FROM oriom7_org_members WHERE org_id=$1::uuid AND subject_id=$2 AND status='active'",org_id,subject)
    if not row: raise HTTPException(403,detail={"code":"organisation_access_denied"})
    if write and row["role"] not in {"owner","admin","member"}: raise HTTPException(403,detail={"code":"organisation_role_required"})

@router.get("/catalogue")
async def catalogue(_subject:str=Depends(authenticated_subject)):
    return {"providers":[{"provider_key":k,"name":n,"provider_type":t} for k,n,t in PROVIDERS],
            "count":len(PROVIDERS),"note":"Catalogue is a discovery list, not a guarantee of API access, regional availability, commercial eligibility or current model availability."}

@router.get("/organisations/{org_id}/providers")
async def list_providers(org_id:str,request:Request,subject:str=Depends(authenticated_subject)):
    async with _pool(request).acquire() as c:
        await _membership(c,org_id,subject)
        rows=await c.fetch("""SELECT provider_id::text,provider_key,provider_type,enabled,billing_currency,notes,created_at
          FROM oriom7_ai_model_providers WHERE org_id=$1::uuid ORDER BY provider_key""",org_id)
    return {"providers":[dict(r) for r in rows]}

@router.post("/organisations/{org_id}/providers",status_code=201)
async def enable_provider(org_id:str,payload:ProviderEnable,request:Request,subject:str=Depends(authenticated_subject)):
    async with _pool(request).acquire() as c:
        await _membership(c,org_id,subject,True)
        row=await c.fetchrow("""INSERT INTO oriom7_ai_model_providers(org_id,provider_key,provider_type,billing_currency,notes)
          VALUES($1::uuid,$2,$3,$4,$5) ON CONFLICT(org_id,provider_key) DO UPDATE SET
          provider_type=EXCLUDED.provider_type,billing_currency=EXCLUDED.billing_currency,notes=EXCLUDED.notes,enabled=TRUE,updated_at=NOW()
          RETURNING provider_id::text,provider_key,provider_type,enabled,billing_currency,notes""",
          org_id,payload.provider_key,payload.provider_type,payload.billing_currency,payload.notes)
    return {"provider":dict(row)}

@router.post("/organisations/{org_id}/usage",status_code=201)
async def record_usage(org_id:str,payload:UsageCreate,request:Request,subject:str=Depends(authenticated_subject)):
    if payload.successful_requests>payload.request_count:
        raise HTTPException(422,detail={"code":"successful_requests_exceed_request_count"})
    async with _pool(request).acquire() as c:
        await _membership(c,org_id,subject,True)
        enabled=await c.fetchval("SELECT EXISTS(SELECT 1 FROM oriom7_ai_model_providers WHERE org_id=$1::uuid AND provider_key=$2 AND enabled=TRUE)",org_id,payload.provider_key)
        if not enabled: raise HTTPException(422,detail={"code":"provider_not_enabled"})
        row=await c.fetchrow("""INSERT INTO oriom7_ai_model_usage
          (org_id,provider_key,model_owner,model_id,task_type,request_count,successful_requests,input_tokens,output_tokens,cached_input_tokens,image_units,audio_seconds,video_seconds,latency_ms,cost_microusd,cost_source,occurred_at)
          VALUES($1::uuid,$2,$3,$4,$5,$6,$7,$8,$9,$10,$11,$12,$13,$14,$15,$16,COALESCE($17,NOW()))
          RETURNING usage_id::text,provider_key,model_id,request_count,cost_microusd,cost_source,occurred_at""",
          org_id,payload.provider_key,payload.model_owner,payload.model_id,payload.task_type,payload.request_count,payload.successful_requests,
          payload.input_tokens,payload.output_tokens,payload.cached_input_tokens,payload.image_units,payload.audio_seconds,payload.video_seconds,
          payload.latency_ms,payload.cost_microusd,payload.cost_source,payload.occurred_at)
    return {"usage_record":dict(row),"cost_usd":payload.cost_microusd/1_000_000}

@router.get("/organisations/{org_id}/summary")
async def economics_summary(org_id:str,request:Request,subject:str=Depends(authenticated_subject)):
    async with _pool(request).acquire() as c:
        await _membership(c,org_id,subject)
        totals=await c.fetchrow("""SELECT COALESCE(SUM(request_count),0)::bigint requests,
          COALESCE(SUM(successful_requests),0)::bigint successful_requests,
          COALESCE(SUM(input_tokens),0)::bigint input_tokens,COALESCE(SUM(output_tokens),0)::bigint output_tokens,
          COALESCE(SUM(cached_input_tokens),0)::bigint cached_input_tokens,
          COALESCE(SUM(cost_microusd),0)::bigint cost_microusd,
          AVG(latency_ms) FILTER(WHERE latency_ms IS NOT NULL) average_latency_ms
          FROM oriom7_ai_model_usage WHERE org_id=$1::uuid""",org_id)
        rows=await c.fetch("""SELECT provider_key,model_owner,model_id,task_type,
          SUM(request_count)::bigint requests,SUM(successful_requests)::bigint successful_requests,
          SUM(input_tokens)::bigint input_tokens,SUM(output_tokens)::bigint output_tokens,
          SUM(cached_input_tokens)::bigint cached_input_tokens,SUM(cost_microusd)::bigint cost_microusd,
          AVG(latency_ms) FILTER(WHERE latency_ms IS NOT NULL) average_latency_ms
          FROM oriom7_ai_model_usage WHERE org_id=$1::uuid
          GROUP BY provider_key,model_owner,model_id,task_type ORDER BY SUM(cost_microusd) DESC""",org_id)
    return {"summary":dict(totals),"by_model":[dict(r) for r in rows],"currency":"USD",
      "cost_usd":totals["cost_microusd"]/1_000_000,
      "success_rate":(totals["successful_requests"]/totals["requests"]) if totals["requests"] else None,
      "note":"Costs are the amounts recorded in the ledger, not live provider invoices. Provider/model pricing and cost-per-token calculations require verified rate cards or invoice imports."}
