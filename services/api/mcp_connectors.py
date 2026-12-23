"""Governed MCP Streamable HTTP connector registry and approval-gated tool calls."""
from __future__ import annotations
import ipaddress, json, os, socket, uuid
from urllib.parse import urlparse
import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from accessibility import authenticated_subject

router=APIRouter(prefix="/v1/mcp",tags=["mcp-connectors"])
PROTOCOL_VERSION="2025-03-26"
MAX_RESPONSE_BYTES=1_000_000
TIMEOUT=httpx.Timeout(20.0,connect=5.0)

class ServerCreate(BaseModel):
 model_config=ConfigDict(extra="forbid")
 name:str=Field(min_length=2,max_length=120)
 endpoint_url:str=Field(min_length=12,max_length=2000)
 auth_type:str=Field(default="none",pattern="^(none|bearer_env)$")
 credential_env_name:str|None=Field(default=None,min_length=3,max_length=128)

class ActionCreate(BaseModel):
 model_config=ConfigDict(extra="forbid")
 tool_name:str=Field(min_length=1,max_length=200)
 arguments:dict=Field(default_factory=dict)

def _pool(request):
 pool=getattr(request.app.state,"database_pool",None)
 if pool is None: raise HTTPException(503,detail={"code":"database_not_configured"})
 return pool

async def _member(conn,org_id,subject,write=False):
 row=await conn.fetchrow("SELECT role FROM oriom7_org_members WHERE org_id=$1::uuid AND subject_id=$2 AND status='active'",org_id,subject)
 if not row: raise HTTPException(403,detail={"code":"organisation_access_denied"})
 if write and row["role"] not in {"owner","admin","member"}: raise HTTPException(403,detail={"code":"organisation_role_required"})
 return row["role"]

def _validate_endpoint(value):
 parsed=urlparse(value)
 if parsed.scheme!="https" or not parsed.hostname or parsed.username or parsed.password or parsed.fragment:
  raise HTTPException(422,detail={"code":"mcp_endpoint_must_be_https_without_userinfo"})
 host=parsed.hostname.lower()
 if host in {"localhost","localhost.localdomain"} or host.endswith(".localhost") or host.endswith(".local"):
  raise HTTPException(422,detail={"code":"mcp_endpoint_host_not_allowed"})
 try:
  ip=ipaddress.ip_address(host)
  if not ip.is_global: raise HTTPException(422,detail={"code":"mcp_endpoint_ip_not_public"})
 except ValueError:
  try: addresses={x[4][0] for x in socket.getaddrinfo(host,None,type=socket.SOCK_STREAM)}
  except OSError: raise HTTPException(422,detail={"code":"mcp_endpoint_dns_failed"})
  if not addresses or any(not ipaddress.ip_address(x).is_global for x in addresses):
   raise HTTPException(422,detail={"code":"mcp_endpoint_resolves_to_non_public_ip"})
 return value

def _headers(server):
 headers={"Accept":"application/json, text/event-stream","Content-Type":"application/json"}
 if server["auth_type"]=="bearer_env":
  name=server["credential_env_name"]; secret=os.getenv(name or "")
  if not secret: raise HTTPException(503,detail={"code":"mcp_credential_not_configured","credential_env_name":name})
  headers["Authorization"]="Bearer "+secret
 return headers

def _decode_response(response):
 if len(response.content)>MAX_RESPONSE_BYTES: raise HTTPException(502,detail={"code":"mcp_response_too_large"})
 if response.status_code>=400: raise HTTPException(502,detail={"code":"mcp_remote_http_error","status":response.status_code})
 content_type=response.headers.get("content-type","")
 if "text/event-stream" in content_type:
  for line in response.text.splitlines():
   if line.startswith("data:"):
    raw=line[5:].strip()
    if raw and raw!="[DONE]":
     try:return json.loads(raw)
     except json.JSONDecodeError:continue
  return {}
 if not response.content:return {}
 try:return response.json()
 except ValueError: raise HTTPException(502,detail={"code":"mcp_invalid_json_response"})

async def _rpc(server,method,params=None,notify=False):
 endpoint=_validate_endpoint(server["endpoint_url"])
 headers=_headers(server)
 async with httpx.AsyncClient(timeout=TIMEOUT,follow_redirects=False,trust_env=False) as client:
  init={"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":PROTOCOL_VERSION,"capabilities":{},"clientInfo":{"name":"ORIOM7","version":"1.0"}}}
  response=await client.post(endpoint,headers=headers,json=init)
  data=_decode_response(response)
  if data.get("error"): raise HTTPException(502,detail={"code":"mcp_initialize_failed","message":str(data["error"])[:500]})
  session=response.headers.get("mcp-session-id")
  if session: headers["Mcp-Session-Id"]=session
  await client.post(endpoint,headers=headers,json={"jsonrpc":"2.0","method":"notifications/initialized"})
  if notify:return {}
  request={"jsonrpc":"2.0","id":2,"method":method,"params":params or {}}
  response=await client.post(endpoint,headers=headers,json=request)
  data=_decode_response(response)
  if data.get("error"): raise HTTPException(502,detail={"code":"mcp_rpc_error","message":str(data["error"])[:500]})
  return data.get("result",{})

@router.post("/organisations/{org_id}/servers",status_code=201)
async def register_server(org_id:str,payload:ServerCreate,request:Request,subject:str=Depends(authenticated_subject)):
 if payload.auth_type=="bearer_env":
  if not payload.credential_env_name or not payload.credential_env_name.isidentifier() or not payload.credential_env_name.isupper():
   raise HTTPException(422,detail={"code":"invalid_credential_environment_variable"})
 elif payload.credential_env_name is not None: raise HTTPException(422,detail={"code":"credential_reference_not_used"})
 _validate_endpoint(payload.endpoint_url)
 pool=_pool(request)
 async with pool.acquire() as conn:
  await _member(conn,org_id,subject,True)
  row=await conn.fetchrow("""INSERT INTO oriom7_mcp_servers(org_id,name,endpoint_url,auth_type,credential_env_name,created_by)
   VALUES($1::uuid,$2,$3,$4,$5,$6) RETURNING server_id::text,name,endpoint_url,auth_type,enabled,created_at""",
   org_id,payload.name,payload.endpoint_url,payload.auth_type,payload.credential_env_name,subject)
 return {"server":dict(row),"note":"Secrets are referenced by environment-variable name and are never stored in the database."}

@router.get("/organisations/{org_id}/servers")
async def list_servers(org_id:str,request:Request,subject:str=Depends(authenticated_subject)):
 pool=_pool(request)
 async with pool.acquire() as conn:
  await _member(conn,org_id,subject)
  rows=await conn.fetch("""SELECT server_id::text,name,endpoint_url,auth_type,enabled,protocol_version,
   server_info,capabilities,discovered_at,created_at FROM oriom7_mcp_servers WHERE org_id=$1::uuid ORDER BY created_at DESC""",org_id)
 return {"servers":[dict(x) for x in rows]}

@router.post("/organisations/{org_id}/servers/{server_id}/discover")
async def discover_server(org_id:str,server_id:uuid.UUID,request:Request,subject:str=Depends(authenticated_subject)):
 pool=_pool(request)
 async with pool.acquire() as conn:
  await _member(conn,org_id,subject,True)
  server=await conn.fetchrow("SELECT * FROM oriom7_mcp_servers WHERE org_id=$1::uuid AND server_id=$2 AND enabled=TRUE",org_id,server_id)
 if not server: raise HTTPException(404,detail={"code":"mcp_server_not_found"})
 init=await _rpc(server,"initialize")
 tools=await _rpc(server,"tools/list")
 resources=await _rpc(server,"resources/list")
 prompts=await _rpc(server,"prompts/list")
 tool_rows=tools.get("tools",[])
 if len(tool_rows)>500: raise HTTPException(502,detail={"code":"mcp_tool_catalogue_too_large"})
 async with pool.acquire() as conn:
  async with conn.transaction():
   await conn.execute("DELETE FROM oriom7_mcp_tools WHERE server_id=$1",server_id)
   for item in tool_rows:
    if not isinstance(item,dict) or not isinstance(item.get("name"),str):continue
    await conn.execute("""INSERT INTO oriom7_mcp_tools(server_id,tool_name,description,input_schema)
     VALUES($1,$2,$3,$4::jsonb) ON CONFLICT(server_id,tool_name) DO UPDATE SET description=EXCLUDED.description,input_schema=EXCLUDED.input_schema,discovered_at=NOW()""",
     server_id,item["name"][:200],str(item.get("description",""))[:4000],json.dumps(item.get("inputSchema") or {}))
   info=init.get("serverInfo") or {}; caps=init.get("capabilities") or {}
   await conn.execute("""UPDATE oriom7_mcp_servers SET protocol_version=$2,server_info=$3::jsonb,
    capabilities=$4::jsonb,discovered_at=NOW(),updated_at=NOW() WHERE server_id=$1""",
    server_id,init.get("protocolVersion"),json.dumps(info),json.dumps({"mcp":caps,"tool_count":len(tool_rows),"resource_count":len(resources.get("resources",[])),"prompt_count":len(prompts.get("prompts",[]))}))
 return {"server_info":info,"protocol_version":init.get("protocolVersion"),"tools":tool_rows,
  "resources":resources.get("resources",[]),"prompts":prompts.get("prompts",[]),
  "counts":{"tools":len(tool_rows),"resources":len(resources.get("resources",[])),"prompts":len(prompts.get("prompts",[]))}}

@router.get("/organisations/{org_id}/servers/{server_id}/tools")
async def list_tools(org_id:str,server_id:uuid.UUID,request:Request,subject:str=Depends(authenticated_subject)):
 pool=_pool(request)
 async with pool.acquire() as conn:
  await _member(conn,org_id,subject)
  server=await conn.fetchrow("SELECT server_id FROM oriom7_mcp_servers WHERE org_id=$1::uuid AND server_id=$2",org_id,server_id)
  if not server: raise HTTPException(404,detail={"code":"mcp_server_not_found"})
  rows=await conn.fetch("SELECT tool_name,description,input_schema,discovered_at FROM oriom7_mcp_tools WHERE server_id=$1 ORDER BY tool_name",server_id)
 return {"tools":[dict(x) for x in rows]}

@router.post("/organisations/{org_id}/servers/{server_id}/actions",status_code=202)
async def request_action(org_id:str,server_id:uuid.UUID,payload:ActionCreate,request:Request,subject:str=Depends(authenticated_subject)):
 pool=_pool(request)
 async with pool.acquire() as conn:
  await _member(conn,org_id,subject,True)
  server=await conn.fetchrow("SELECT server_id FROM oriom7_mcp_servers WHERE org_id=$1::uuid AND server_id=$2 AND enabled=TRUE",org_id,server_id)
  tool=await conn.fetchrow("SELECT tool_name FROM oriom7_mcp_tools WHERE server_id=$1 AND tool_name=$2",server_id,payload.tool_name)
  if not server or not tool: raise HTTPException(404,detail={"code":"mcp_server_or_tool_not_found"})
  row=await conn.fetchrow("""INSERT INTO oriom7_mcp_actions(org_id,server_id,requested_by,tool_name,arguments)
   VALUES($1::uuid,$2,$3,$4,$5::jsonb) RETURNING action_id::text,status,created_at""",
   org_id,server_id,subject,payload.tool_name,json.dumps(payload.arguments))
 return {"action":dict(row),"message":"Tool call is pending human approval. No remote tool was invoked."}

@router.post("/organisations/{org_id}/actions/{action_id}/approve",status_code=202)
async def approve_action(org_id:str,action_id:uuid.UUID,request:Request,subject:str=Depends(authenticated_subject)):
 pool=_pool(request)
 async with pool.acquire() as conn:
  await _member(conn,org_id,subject,True)
  async with conn.transaction():
   row=await conn.fetchrow("""SELECT a.*,s.endpoint_url,s.auth_type,s.credential_env_name,s.enabled
    FROM oriom7_mcp_actions a JOIN oriom7_mcp_servers s USING(server_id)
    WHERE a.org_id=$1::uuid AND a.action_id=$2 FOR UPDATE OF a""",org_id,action_id)
   if not row: raise HTTPException(404,detail={"code":"mcp_action_not_found"})
   if row["status"]!="pending_approval": raise HTTPException(409,detail={"code":"mcp_action_not_pending"})
   if not row["enabled"]: raise HTTPException(409,detail={"code":"mcp_server_disabled"})
   await conn.execute("UPDATE oriom7_mcp_actions SET status='approved',approved_by=$2,approved_at=NOW() WHERE action_id=$1",action_id,subject)
   await conn.execute("INSERT INTO oriom7_mcp_actions(org_id,server_id,requested_by,tool_name,arguments,status,approved_by,approved_at) VALUES($1::uuid,$2,$3,$4,$5::jsonb,'executing',$6,NOW())",org_id,row["server_id"],row["requested_by"],row["tool_name"],json.dumps(row["arguments"]) if isinstance(row["arguments"],dict) else row["arguments"],subject)
   await conn.execute("UPDATE oriom7_mcp_actions SET status='executing' WHERE action_id=$1",action_id)
   server=dict(row); args=row["arguments"] if isinstance(row["arguments"],dict) else json.loads(row["arguments"])
 try:
  result=await _rpc(server,"tools/call",{"name":row["tool_name"],"arguments":args})
  output={"content":result.get("content",[]),"isError":bool(result.get("isError",False))}
  status="failed" if output["isError"] else "completed"
 except Exception as exc:
  output={"error":type(exc).__name__}; status="failed"
 async with pool.acquire() as conn:
  await conn.execute("UPDATE oriom7_mcp_actions SET status=$2,result=$3::jsonb,error_code=$4,completed_at=NOW() WHERE action_id=$1",
   action_id,status,json.dumps(output), "mcp_tool_execution_failed" if status=="failed" else None)
 return {"action_id":str(action_id),"status":status,"result":output}

@router.get("/organisations/{org_id}/actions")
async def list_actions(org_id:str,request:Request,limit:int=50,subject:str=Depends(authenticated_subject)):
 if limit<1 or limit>200: raise HTTPException(422,detail={"code":"invalid_limit"})
 pool=_pool(request)
 async with pool.acquire() as conn:
  await _member(conn,org_id,subject)
  rows=await conn.fetch("""SELECT action_id::text,server_id::text,tool_name,status,requested_by,approved_by,
   approved_at,error_code,created_at,completed_at FROM oriom7_mcp_actions WHERE org_id=$1::uuid
   ORDER BY created_at DESC LIMIT $2""",org_id,limit)
 return {"actions":[dict(x) for x in rows]}
