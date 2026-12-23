"use client";
import {useEffect,useState} from "react";
type Org={org_id:string;name:string};
type Run={run_id:string;objective:string;status:string;created_at:string};
type Step={step_id:string;sequence_no:number;agent_role:string;objective:string;status:string;requires_approval:boolean;result?:{text?:string;provider?:string;model?:string}};
type Audit={event_id:string;event_type:string;actor_subject:string;created_at:string;detail:unknown};
async function api<T>(path:string,init?:RequestInit):Promise<T>{
 const r=await fetch(path,{...init,credentials:"same-origin",cache:"no-store",headers:{Accept:"application/json",...(init?.body?{"Content-Type":"application/json"}:{}),...init?.headers}});
 const d=await r.json().catch(()=>({}));if(!r.ok)throw new Error(d?.detail?.code||d?.error||`Request failed (${r.status})`);return d as T;
}
export default function AgentWorkspace(){
 const [orgs,setOrgs]=useState<Org[]>([]),[org,setOrg]=useState(""),[runs,setRuns]=useState<Run[]>([]),[selected,setSelected]=useState<{run:Run;steps:Step[];audit_events:Audit[]}|null>(null);
 const [objective,setObjective]=useState(""),[stepObjective,setStepObjective]=useState("Research the objective, analyse findings and identify risks."),[busy,setBusy]=useState(false),[message,setMessage]=useState("Loading agent workspace…");
 async function load(){
  try{const o=await api<{organisations:Org[]}>("/api/developer/enterprise/organisations");setOrgs(o.organisations);const id=org||o.organisations[0]?.org_id;if(id){setOrg(id);const x=await api<{runs:Run[]}>(`/api/developer/agents/organisations/${id}/runs`);setRuns(x.runs);}}
  catch(e){setMessage(e instanceof Error?e.message:"Unable to load agent workspace.");}
 }
 async function chooseOrg(id:string){setOrg(id);setSelected(null);try{const x=await api<{runs:Run[]}>(`/api/developer/agents/organisations/${id}/runs`);setRuns(x.runs);}catch(e){setMessage(e instanceof Error?e.message:"Unable to load runs.");}}
 async function openRun(id:string){if(!org)return;try{const d=await api<{run:Run;steps:Step[];audit_events:Audit[]}>(`/api/developer/agents/organisations/${org}/runs/${id}`);setSelected(d);}catch(e){setMessage(e instanceof Error?e.message:"Unable to open workflow.");}}
 useEffect(()=>{void load();},[]);
 async function create(e:React.FormEvent){e.preventDefault();if(!org)return;setBusy(true);try{const d=await api<{run_id:string}>(
  `/api/developer/agents/organisations/${org}/runs`,{method:"POST",body:JSON.stringify({objective,steps:[
   {agent_role:"researcher",objective:stepObjective,required_tool:"knowledge.search",requires_approval:true},
   {agent_role:"analyst",objective:"Analyse the preceding research output, separate evidence from assumptions and identify risks.",required_tool:"assistant.generate",requires_approval:true},
   {agent_role:"reviewer",objective:"Review the analysis for unsupported claims, omissions and practical next steps.",required_tool:"report.summarise",requires_approval:true}
  ]})});await load();await openRun(d.run_id);setMessage("Workflow created. Each step requires human approval.");}
  catch(e){setMessage(e instanceof Error?e.message:"Could not create workflow.");}finally{setBusy(false);}}
 async function act(step:Step,action:"approve"|"execute"){if(!org||!selected)return;setBusy(true);try{await api(`/api/developer/agents/organisations/${org}/runs/${selected.run.run_id}/steps/${step.step_id}/${action}`,{method:"POST"});await openRun(selected.run.run_id);await load();setMessage(action==="approve"?"Step approved.":"Step executed.");}catch(e){setMessage(e instanceof Error?e.message:"Workflow action failed.");}finally{setBusy(false);}}
 return <section className="developer-content">
  <div className="developer-heading"><div><p className="eyebrow">AUTONOMOUS WORKFLOWS</p><h1>Agent orchestration</h1><p>Coordinate specialist agents with approval gates, controlled tools and an auditable execution history.</p></div></div>
  <p role="status" className="developer-notice">{message}</p>
  <section className="developer-panel"><label htmlFor="agent-org">Organisation</label><select id="agent-org" value={org} onChange={e=>chooseOrg(e.target.value)}>{orgs.map(o=><option key={o.org_id} value={o.org_id}>{o.name}</option>)}</select>
   <h2>Create a workflow</h2><form className="developer-webhook-form" onSubmit={create}>
    <label htmlFor="agent-objective">Workflow objective</label><textarea id="agent-objective" minLength={8} maxLength={6000} required value={objective} onChange={e=>setObjective(e.target.value)}/>
    <label htmlFor="agent-step">Research step</label><textarea id="agent-step" value={stepObjective} onChange={e=>setStepObjective(e.target.value)} required/>
    <button className="primary-button" disabled={busy||!org}>Create three-stage workflow</button>
   </form>
  </section>
  <section className="developer-panel"><h2>Workflow runs</h2><div className="developer-list">{runs.map(r=><button className="developer-list-row" key={r.run_id} onClick={()=>openRun(r.run_id)}><span><strong>{r.objective}</strong><small>{r.run_id}</small></span><span>{r.status}</span></button>)}{!runs.length&&<p className="muted">No agent workflows yet.</p>}</div></section>
  {selected&&<section className="developer-panel"><h2>Execution plan · {selected.run.status}</h2><p>{selected.run.objective}</p>{selected.steps.map(s=><article className="developer-list-row" key={s.step_id}><div><strong>{s.sequence_no}. {s.agent_role}</strong><p>{s.objective}</p><small>{s.required_tool} · {s.status}</small>{s.result?.text&&<pre className="agent-result">{s.result.text}</pre>}</div><div>{s.status==="pending_approval"&&<button className="secondary-button" disabled={busy} onClick={()=>act(s,"approve")}>Approve</button>}{s.status==="ready"&&<button className="primary-button" disabled={busy} onClick={()=>act(s,"execute")}>Queue for worker</button>}</div></article>)}
   <h3>Audit trail</h3><div className="developer-list">{(selected.audit_events||[]).map(event=><div className="developer-list-row" key={event.event_id}><strong>{event.event_type}</strong><small>{event.actor_subject} · {new Date(event.created_at).toLocaleString()}</small></div>)}</div>
  </section>}
 </section>;
}
