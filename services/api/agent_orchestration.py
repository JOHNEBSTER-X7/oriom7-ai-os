"""Tenant-scoped agent orchestration with explicit approvals and auditable execution."""
from __future__ import annotations
import json, uuid
from datetime import datetime, timezone
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from accessibility import authenticated_subject
from model_orchestration import ProviderUnavailable

router=APIRouter(prefix="/v1/agents",tags=["agent-orchestration"])
ROLES={
 "planner":"Break objectives into verifiable sub-tasks and identify dependencies.",
 "researcher":"Research a question using only supplied evidence and identify gaps.",
 "analyst":"Analyse supplied material, state assumptions and distinguish findings from estimates.",
 "engineer":"Produce secure, maintainable technical plans and implementation guidance.",
 "reviewer":"Critically review outputs for correctness, risk and missing evidence.",
 "writer":"Turn approved findings into clear, structured deliverables.",
}
TOOLS={"assistant.generate","knowledge.search","report.summarise"}

class AgentCreate(BaseModel):
 model_config=ConfigDict(extra="forbid")
 name:str=Field(min_length=2,max_length=120)
 role_key:Literal["planner","researcher","analyst","engineer","reviewer","writer"]
 instructions:str=Field(min_length=10,max_length=6000)
 allowed_tools:list[Literal["assistant.generate","knowledge.search","report.summarise"]]=Field(default_factory=lambda:["assistant.generate"],max_length=3)

class StepInput(BaseModel):
 model_config=ConfigDict(extra="forbid")
 agent_id:uuid.UUID|None=None
 agent_role:Literal["planner","researcher","analyst","engineer","reviewer","writer"]="researcher"
 objective:str=Field(min_length=8,max_length=4000)
 required_tool:Literal["assistant.generate","knowledge.search","report.summarise"]="assistant.generate"
 requires_approval:bool=True

class ScheduleCreate(BaseModel):
 model_config=ConfigDict(extra="forbid")
 name:str=Field(min_length=2,max_length=120)
 objective:str=Field(min_length=8,max_length=6000)
 steps:list[StepInput]=Field(min_length=1,max_length=20)
 interval_minutes:int=Field(default=1440,ge=60,le=43200)
 routing_profile:Literal["economy","balanced","quality","low_latency"]="balanced"
 max_cost_usd:float|None=Field(default=None,gt=0,le=100)
 privacy_tier:Literal["standard","restricted"]="standard"

class ScheduleToggle(BaseModel):
 model_config=ConfigDict(extra="forbid")
 enabled:bool

class RunCreate(BaseModel):
 model_config=ConfigDict(extra="forbid")
 objective:str=Field(min_length=8,max_length=6000)
 steps:list[StepInput]=Field(min_length=1,max_length=20)
 routing_profile:Literal["economy","balanced","quality","low_latency"]="balanced"
 max_cost_usd:float|None=Field(default=None,gt=0,le=100)
 privacy_tier:Literal["standard","restricted"]="standard"

async def _pool(request):
 pool=getattr(request.app.state,"database_pool",None)
 if pool is None: raise HTTPException(503,detail={"code":"agent_database_unavailable"})
 return pool

async def _member(conn,org_id,subject,write=False):
 row=await conn.fetchrow("SELECT role FROM oriom7_org_members WHERE org_id=$1::uuid AND subject_id=$2 AND status='active'",org_id,subject)
 if not row: raise HTTPException(403,detail={"code":"organisation_access_denied"})
 if write and row["role"] not in {"owner","admin","member"}: raise HTTPException(403,detail={"code":"organisation_role_required"})
 return row["role"]

def _json(value):
 if isinstance(value,str): return json.loads(value)
 return value

@router.get("/roles")
async def roles(_subject:str=Depends(authenticated_subject)):
 return {"roles":[{"role_key":k,"description":v} for k,v in ROLES.items()],"tools":[
  {"tool":"assistant.generate","description":"Generate a response using configured model routing."},
  {"tool":"knowledge.search","description":"Search the ORIOM7 retrieval index; read-only."},
  {"tool":"report.summarise","description":"Summarise supplied workflow evidence; read-only."}],
  "guardrails":{"arbitrary_code_execution":False,"arbitrary_http_requests":False,"external_side_effects":False}}

@router.post("/organisations/{org_id}/agents",status_code=201)
async def create_agent(org_id:str,payload:AgentCreate,request:Request,subject:str=Depends(authenticated_subject)):
 pool=await _pool(request)
 async with pool.acquire() as conn:
  await _member(conn,org_id,subject,True)
  row=await conn.fetchrow("""INSERT INTO oriom7_agents(org_id,name,role_key,instructions,allowed_tools,created_by)
   VALUES($1::uuid,$2,$3,$4,$5::jsonb,$6) RETURNING agent_id::text,name,role_key,enabled,created_at""",
   org_id,payload.name,payload.role_key,payload.instructions,json.dumps(payload.allowed_tools),subject)
 return {"agent":dict(row)}

@router.get("/organisations/{org_id}/agents")
async def list_agents(org_id:str,request:Request,subject:str=Depends(authenticated_subject)):
 pool=await _pool(request)
 async with pool.acquire() as conn:
  await _member(conn,org_id,subject)
  rows=await conn.fetch("""SELECT agent_id::text,name,role_key,instructions,allowed_tools,enabled,created_at
   FROM oriom7_agents WHERE org_id=$1::uuid ORDER BY created_at DESC""",org_id)
 return {"agents":[{**dict(r),"allowed_tools":_json(r["allowed_tools"])} for r in rows]}

@router.post("/organisations/{org_id}/runs",status_code=202)
async def create_run(org_id:str,payload:RunCreate,request:Request,subject:str=Depends(authenticated_subject)):
 pool=await _pool(request); run_id=str(uuid.uuid4())
 async with pool.acquire() as conn:
  await _member(conn,org_id,subject,True)
  async with conn.transaction():
   run=await conn.fetchrow("""INSERT INTO oriom7_agent_runs(org_id,created_by,objective,status,routing_profile,budget_cap_microusd,privacy_tier)
    VALUES($1::uuid,$2,$3,$4,$5,$6,$7) RETURNING run_id::text,status,created_at""",
    org_id,subject,payload.objective,"awaiting_approval" if any(s.requires_approval for s in payload.steps) else "queued",
    payload.routing_profile,round(payload.max_cost_usd*1_000_000) if payload.max_cost_usd else None,payload.privacy_tier)
   for i,step in enumerate(payload.steps,1):
    role=step.agent_role
    if step.agent_id:
     agent=await conn.fetchrow("SELECT role_key,allowed_tools,enabled FROM oriom7_agents WHERE org_id=$1::uuid AND agent_id=$2",org_id,step.agent_id)
     if not agent or not agent["enabled"]: raise HTTPException(422,detail={"code":"agent_profile_not_available"})
     allowed=_json(agent["allowed_tools"])
     if step.required_tool not in allowed: raise HTTPException(422,detail={"code":"agent_tool_not_permitted"})
     role=agent["role_key"]
    await conn.execute("""INSERT INTO oriom7_agent_steps(run_id,sequence_no,agent_id,agent_role,objective,required_tool,requires_approval,status)
     VALUES($1::uuid,$2,$3,$4,$5,$6,$7,$8)""",run_id,i,step.agent_id,role,step.objective,step.required_tool,step.requires_approval,
     "pending_approval" if step.requires_approval else "ready")
   await conn.execute("""INSERT INTO oriom7_agent_jobs(run_id,step_id)
    SELECT $1::uuid,step_id FROM oriom7_agent_steps WHERE run_id=$1::uuid AND status='ready'
    ON CONFLICT(step_id) DO NOTHING""",run_id)
   await conn.execute("""INSERT INTO oriom7_agent_audit_events(run_id,actor_subject,event_type,detail)
    VALUES($1::uuid,$2,'run_created',$3::jsonb)""",run_id,subject,json.dumps({"step_count":len(payload.steps)}))
 return {"run_id":run_id,"status":run["status"],"step_count":len(payload.steps),"message":"Workflow created. Approval-required steps must be approved before execution."}

@router.get("/organisations/{org_id}/runs")
async def list_runs(org_id:str,request:Request,limit:int=20,offset:int=0,subject:str=Depends(authenticated_subject)):
 if limit<1 or limit>100 or offset<0: raise HTTPException(422,detail={"code":"invalid_pagination"})
 pool=await _pool(request)
 async with pool.acquire() as conn:
  await _member(conn,org_id,subject)
  rows=await conn.fetch("""SELECT run_id::text,objective,status,routing_profile,privacy_tier,created_at,completed_at
   FROM oriom7_agent_runs WHERE org_id=$1::uuid ORDER BY created_at DESC LIMIT $2 OFFSET $3""",org_id,limit,offset)
 return {"runs":[dict(r) for r in rows],"limit":limit,"offset":offset}

@router.get("/organisations/{org_id}/runs/{run_id}")
async def get_run(org_id:str,run_id:uuid.UUID,request:Request,subject:str=Depends(authenticated_subject)):
 pool=await _pool(request)
 async with pool.acquire() as conn:
  await _member(conn,org_id,subject)
  run=await conn.fetchrow("""SELECT run_id::text,objective,status,routing_profile,budget_cap_microusd,privacy_tier,created_at,started_at,completed_at
   FROM oriom7_agent_runs WHERE org_id=$1::uuid AND run_id=$2""",org_id,run_id)
  if not run: raise HTTPException(404,detail={"code":"agent_run_not_found"})
  steps=await conn.fetch("""SELECT step_id::text,sequence_no,agent_role,objective,required_tool,requires_approval,approved_by,approved_at,status,result,error_code,started_at,completed_at
   FROM oriom7_agent_steps WHERE run_id=$1 ORDER BY sequence_no""",run_id)
 events=await conn.fetch("""SELECT event_id::text,step_id::text,actor_subject,event_type,detail,created_at
   FROM oriom7_agent_audit_events WHERE run_id=$1 ORDER BY created_at""",run_id)
 return {"run":dict(run),"steps":[{**dict(s),"result":_json(s["result"])} for s in steps],
  "audit_events":[{**dict(e),"detail":_json(e["detail"])} for e in events]}

@router.post("/organisations/{org_id}/runs/{run_id}/steps/{step_id}/approve")
async def approve_step(org_id:str,run_id:uuid.UUID,step_id:uuid.UUID,request:Request,subject:str=Depends(authenticated_subject)):
 pool=await _pool(request)
 async with pool.acquire() as conn:
  await _member(conn,org_id,subject,True)
  async with conn.transaction():
   row=await conn.fetchrow("""SELECT s.status,s.requires_approval FROM oriom7_agent_steps s JOIN oriom7_agent_runs r ON r.run_id=s.run_id
    WHERE r.org_id=$1::uuid AND r.run_id=$2 AND s.step_id=$3 FOR UPDATE OF s""",org_id,run_id,step_id)
   if not row: raise HTTPException(404,detail={"code":"agent_step_not_found"})
   if not row["requires_approval"]: raise HTTPException(409,detail={"code":"approval_not_required"})
   if row["status"]!="pending_approval": raise HTTPException(409,detail={"code":"step_not_awaiting_approval"})
   await conn.execute("""UPDATE oriom7_agent_steps SET status='ready',approved_by=$2,approved_at=NOW() WHERE step_id=$1::uuid""",str(step_id),subject)
   await conn.execute("""UPDATE oriom7_agent_runs SET status='queued' WHERE run_id=$1 AND status='awaiting_approval'""",run_id)
   await conn.execute("""INSERT INTO oriom7_agent_jobs(run_id,step_id)
    VALUES($1,$2) ON CONFLICT(step_id) DO NOTHING""",run_id,step_id)
   await conn.execute("""INSERT INTO oriom7_agent_audit_events(run_id,step_id,actor_subject,event_type)
    VALUES($1,$2,$3,'step_approved')""",run_id,step_id,subject)
 return {"run_id":str(run_id),"step_id":str(step_id),"status":"ready"}

@router.post("/organisations/{org_id}/runs/{run_id}/steps/{step_id}/execute",status_code=202)
async def execute_step(org_id:str,run_id:uuid.UUID,step_id:uuid.UUID,request:Request,subject:str=Depends(authenticated_subject)):
 pool=await _pool(request)
 async with pool.acquire() as conn:
  await _member(conn,org_id,subject,True)
  async with conn.transaction():
   row=await conn.fetchrow("""SELECT s.status,s.requires_approval,s.approved_by,r.status AS run_status
    FROM oriom7_agent_steps s JOIN oriom7_agent_runs r ON r.run_id=s.run_id
    WHERE r.org_id=$1::uuid AND r.run_id=$2 AND s.step_id=$3 FOR UPDATE OF s""",org_id,run_id,step_id)
   if not row: raise HTTPException(404,detail={"code":"agent_step_not_found"})
   if row["status"]!="ready": raise HTTPException(409,detail={"code":"step_not_ready"})
   if row["requires_approval"] and not row["approved_by"]: raise HTTPException(403,detail={"code":"approval_required"})
   if row["run_status"] in {"cancelled","completed","failed"}: raise HTTPException(409,detail={"code":"agent_run_terminal"})
   earlier=await conn.fetchval("SELECT count(*) FROM oriom7_agent_steps WHERE run_id=$1 AND sequence_no<(SELECT sequence_no FROM oriom7_agent_steps WHERE step_id=$2) AND status<>'completed'",run_id,step_id)
   if earlier: raise HTTPException(409,detail={"code":"earlier_steps_incomplete"})
   await conn.execute("""INSERT INTO oriom7_agent_jobs(run_id,step_id)
    VALUES($1,$2) ON CONFLICT(step_id) DO NOTHING""",run_id,step_id)
 return {"run_id":str(run_id),"step_id":str(step_id),"status":"queued","message":"Step queued for the ORIOM7 background worker."}

@router.post("/organisations/{org_id}/schedules",status_code=201)
async def create_schedule(org_id:str,payload:ScheduleCreate,request:Request,subject:str=Depends(authenticated_subject)):
 pool=await _pool(request)
 async with pool.acquire() as conn:
  await _member(conn,org_id,subject,True)
  for step in payload.steps:
   if step.agent_id:
    profile=await conn.fetchrow("SELECT allowed_tools,enabled FROM oriom7_agents WHERE org_id=$1::uuid AND agent_id=$2",org_id,step.agent_id)
    if not profile or not profile["enabled"] or step.required_tool not in _json(profile["allowed_tools"]):
     raise HTTPException(422,detail={"code":"agent_profile_or_tool_not_available"})
  row=await conn.fetchrow("""INSERT INTO oriom7_agent_schedules(org_id,created_by,name,objective,steps,routing_profile,
    budget_cap_microusd,privacy_tier,interval_minutes,next_run_at)
    VALUES($1::uuid,$2,$3,$4,$5::jsonb,$6,$7,$8,$9,NOW()+($9*INTERVAL '1 minute'))
    RETURNING schedule_id::text,name,enabled,interval_minutes,next_run_at""",
    org_id,subject,payload.name,payload.objective,json.dumps([s.model_dump(mode="json") for s in payload.steps]),
    payload.routing_profile,round(payload.max_cost_usd*1_000_000) if payload.max_cost_usd else None,
    payload.privacy_tier,payload.interval_minutes)
 return {"schedule":dict(row),"note":"A worker must be running to dispatch due schedules."}

@router.get("/organisations/{org_id}/schedules")
async def list_schedules(org_id:str,request:Request,subject:str=Depends(authenticated_subject)):
 pool=await _pool(request)
 async with pool.acquire() as conn:
  await _member(conn,org_id,subject)
  rows=await conn.fetch("""SELECT schedule_id::text,name,objective,interval_minutes,enabled,next_run_at,
    last_run_id::text,routing_profile,privacy_tier,created_at FROM oriom7_agent_schedules
    WHERE org_id=$1::uuid ORDER BY created_at DESC""",org_id)
 return {"schedules":[dict(r) for r in rows]}

@router.patch("/organisations/{org_id}/schedules/{schedule_id}")
async def toggle_schedule(org_id:str,schedule_id:uuid.UUID,payload:ScheduleToggle,request:Request,subject:str=Depends(authenticated_subject)):
 pool=await _pool(request)
 async with pool.acquire() as conn:
  await _member(conn,org_id,subject,True)
  row=await conn.fetchrow("""UPDATE oriom7_agent_schedules SET enabled=$3,updated_at=NOW()
   WHERE org_id=$1::uuid AND schedule_id=$2 RETURNING schedule_id::text,enabled,next_run_at""",org_id,schedule_id,payload.enabled)
 if not row: raise HTTPException(404,detail={"code":"agent_schedule_not_found"})
 return {"schedule":dict(row)}

@router.get("/organisations/{org_id}/jobs")
async def list_jobs(org_id:str,request:Request,limit:int=50,subject:str=Depends(authenticated_subject)):
 if limit<1 or limit>200: raise HTTPException(422,detail={"code":"invalid_limit"})
 pool=await _pool(request)
 async with pool.acquire() as conn:
  await _member(conn,org_id,subject)
  rows=await conn.fetch("""SELECT j.job_id::text,j.status,j.attempts,j.max_attempts,j.available_at,
    j.locked_at,j.last_error,j.created_at,s.step_id::text,s.agent_role,s.sequence_no,r.run_id::text,r.objective
   FROM oriom7_agent_jobs j JOIN oriom7_agent_runs r ON r.run_id=j.run_id
   JOIN oriom7_agent_steps s ON s.step_id=j.step_id
   WHERE r.org_id=$1::uuid ORDER BY j.created_at DESC LIMIT $2""",org_id,limit)
 return {"jobs":[dict(row) for row in rows],"limit":limit}

@router.post("/organisations/{org_id}/runs/{run_id}/cancel")
async def cancel_run(org_id:str,run_id:uuid.UUID,request:Request,subject:str=Depends(authenticated_subject)):
 pool=await _pool(request)
 async with pool.acquire() as conn:
  await _member(conn,org_id,subject,True)
  async with conn.transaction():
   status=await conn.fetchval("SELECT status FROM oriom7_agent_runs WHERE org_id=$1::uuid AND run_id=$2 FOR UPDATE",org_id,run_id)
   if status is None: raise HTTPException(404,detail={"code":"agent_run_not_found"})
   if status in {"completed","failed","cancelled"}: raise HTTPException(409,detail={"code":"agent_run_terminal"})
   await conn.execute("UPDATE oriom7_agent_runs SET status='cancelled',completed_at=NOW() WHERE run_id=$1",run_id)
   await conn.execute("UPDATE oriom7_agent_steps SET status='skipped' WHERE run_id=$1 AND status IN ('pending_approval','ready')",run_id)
   await conn.execute("UPDATE oriom7_agent_jobs SET status='cancelled',locked_at=NULL,locked_by=NULL,updated_at=NOW() WHERE run_id=$1 AND status IN ('pending','running')",run_id)
   await conn.execute("""INSERT INTO oriom7_agent_audit_events(run_id,actor_subject,event_type)
    VALUES($1,$2,'run_cancelled')""",run_id,subject)
 return {"run_id":str(run_id),"status":"cancelled"}

class IntelligenceOrchestrationRequest(BaseModel):
 model_config=ConfigDict(extra="forbid")
 objective:str=Field(min_length=12,max_length=6000)
 domains:list[Literal[
  "global_research","technology","patent_ip","researcher","investment_funding",
  "commercialisation","corporate","market","financial","supply_chain","regulatory"
 ]]=Field(min_length=1,max_length=8)
 routing_profile:Literal["economy","balanced","quality","low_latency"]="balanced"
 max_cost_usd:float|None=Field(default=None,gt=0,le=100)
 privacy_tier:Literal["standard","restricted"]="standard"


INTELLIGENCE_DOMAIN_STEPS={
 "global_research":("researcher","knowledge.search","Discover relevant evidence, sources and research gaps."),
 "technology":("researcher","knowledge.search","Identify technologies, capabilities, maturity signals and source provenance."),
 "patent_ip":("analyst","knowledge.search","Examine patent, IP, ownership and legal-status evidence; flag matters requiring professional review."),
 "researcher":("researcher","knowledge.search","Identify relevant researchers, affiliations and collaboration evidence without inferring identity."),
 "investment_funding":("analyst","knowledge.search","Assess funding sources, investment mandates, eligibility evidence and unknown requirements."),
 "commercialisation":("analyst","knowledge.search","Assess technology-transfer, licensing, spinout and commercialisation pathways."),
 "corporate":("researcher","knowledge.search","Research relevant organisations, corporate relationships and disclosed evidence."),
 "market":("analyst","knowledge.search","Assess market structure, demand signals, competitors and geographic gaps."),
 "financial":("analyst","knowledge.search","Analyse supplied financial evidence, assumptions, sensitivities and limitations."),
 "supply_chain":("researcher","knowledge.search","Map suppliers, dependencies, logistics and trade evidence."),
 "regulatory":("analyst","knowledge.search","Identify relevant regulatory sources and unresolved jurisdiction-specific questions."),
}


@router.post("/organisations/{org_id}/intelligence/orchestrate",status_code=202)
async def orchestrate_intelligence(
 org_id:str,payload:IntelligenceOrchestrationRequest,request:Request,
 subject:str=Depends(authenticated_subject)
):
 """Create an auditable, approval-gated multi-domain intelligence workflow."""
 ordered=list(dict.fromkeys(payload.domains))
 steps=[
  StepInput(agent_role="planner",objective="Translate the requested objective into verifiable questions, evidence requirements and dependencies.",required_tool="assistant.generate",requires_approval=True)
 ]
 for domain in ordered:
  role,tool,task=INTELLIGENCE_DOMAIN_STEPS[domain]
  steps.append(StepInput(agent_role=role,objective=f"{task} Domain: {domain}. Overall objective: {payload.objective}",required_tool=tool,requires_approval=True))
 steps.extend([
  StepInput(agent_role="analyst",objective="Reconcile cross-domain findings, identify contradictions, distinguish evidence from inference and list material unknowns.",required_tool="report.summarise",requires_approval=True),
  StepInput(agent_role="reviewer",objective="Review the proposed intelligence output for provenance, unsupported claims, privacy, safety and decision risks.",required_tool="report.summarise",requires_approval=True),
 ])
 run_payload=RunCreate(
  objective=payload.objective+" [ORIOM7 domains: "+", ".join(ordered)+"]",
  steps=steps,routing_profile=payload.routing_profile,
  max_cost_usd=payload.max_cost_usd,privacy_tier=payload.privacy_tier
 )
 result=await create_run(org_id,run_payload,request,subject)
 return {
  **result,
  "engine":"ORIOM7 Intelligence Orchestration Engine",
  "domains":ordered,
  "workflow_stages":["planning", "domain_intelligence", "cross_domain_synthesis", "evidence_and_risk_review"],
  "approval_policy":"Every generated step requires explicit organisation-member approval before it can be queued.",
  "execution_note":"This endpoint creates an auditable workflow using the existing agent job infrastructure. A configured background worker is required to execute approved jobs.",
  "guardrails":["No external side effects are authorised by this endpoint.","No funding, legal, identity, ownership or regulatory conclusion is treated as verified without supporting evidence.","Provider availability, connector permissions and background-worker operation are deployment dependencies."]
 }
