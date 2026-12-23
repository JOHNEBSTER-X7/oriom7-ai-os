"use client";
import {useCallback,useEffect,useState} from "react";
type Client={client_id:string;name:string;scopes:string[];redirect_uris:string[];status:string;created_at:string;last_used_at?:string|null};
type Audit={audit_id:string;event_type:string;resource_type:string;resource_id?:string;created_at:string;metadata:Record<string,unknown>};
async function call<T>(path:string,init?:RequestInit):Promise<T>{
 const r=await fetch(path,{...init,credentials:"same-origin",cache:"no-store",headers:{Accept:"application/json",...(init?.body?{"Content-Type":"application/json"}:{}),...init?.headers}});
 const p=await r.json().catch(()=>({}));if(!r.ok)throw new Error(p?.detail?.code||p?.detail?.message||p?.error||"Request failed");return p as T;
}
export default function OAuthClientManager({orgId}:{orgId:string}){
 const [clients,setClients]=useState<Client[]>([]);const [events,setEvents]=useState<Audit[]>([]);
 const [name,setName]=useState("My integration");const [redirectUri,setRedirectUri]=useState("");const [scopes,setScopes]=useState(["prompt:read"]);
 const [secret,setSecret]=useState("");const [message,setMessage]=useState("");const [busy,setBusy]=useState(false);
 const load=useCallback(async()=>{if(!orgId)return;try{const [c,a]=await Promise.all([
  call<{clients:Client[]}>(`/api/developer/oauth/organisations/${orgId}/clients`),
  call<{events:Audit[]}>(`/api/developer/oauth/organisations/${orgId}/audit-events?limit=30`)]);
  setClients(c.clients||[]);setEvents(a.events||[]);
 }catch(e){setMessage(e instanceof Error?e.message:"Could not load OAuth data.");}},[orgId]);
 useEffect(()=>{void load();},[load]);
 async function create(e:React.FormEvent){e.preventDefault();setBusy(true);try{
  const r=await call<{client_secret:string}>(`/api/developer/oauth/organisations/${orgId}/clients`,{method:"POST",body:JSON.stringify({name,scopes,redirect_uris:[redirectUri],grant_types:["client_credentials","authorization_code","refresh_token"]})});
  setSecret(r.client_secret);setMessage("OAuth client created. Copy the secret now; it is shown once.");await load();
 }catch(e){setMessage(e instanceof Error?e.message:"Could not create client.");}finally{setBusy(false);}}
 async function rotate(id:string){if(!window.confirm("Rotate this client secret? Existing access tokens will be revoked."))return;try{
  const r=await call<{client_secret:string}>(`/api/developer/oauth/organisations/${orgId}/clients/${id}/rotate-secret`,{method:"POST"});
  setSecret(r.client_secret);setMessage("Secret rotated; previous secret and tokens invalidated.");await load();
 }catch(e){setMessage(e instanceof Error?e.message:"Rotation failed.");}}
 async function revoke(id:string){if(!window.confirm("Revoke this OAuth client and all its tokens?"))return;try{
  await call(`/api/developer/oauth/organisations/${orgId}/clients/${id}`,{method:"DELETE"});setMessage("OAuth client revoked.");await load();
 }catch(e){setMessage(e instanceof Error?e.message:"Revocation failed.");}}
 const choices=["prompt:read"];
 return <section className="developer-panel"><div className="developer-panel-heading"><div><p className="eyebrow">APPLICATION SECURITY</p><h2>OAuth applications</h2></div></div>
 <p className="note">Confidential applications support OAuth 2.0 client_credentials and authorisation-code + PKCE. Register the exact HTTPS callback URL. Keep client secrets server-side; browser and mobile apps should not embed a client secret.</p>
 <form className="developer-webhook-form" onSubmit={create}><label htmlFor="oauth-name">Application name</label><input id="oauth-name" value={name} onChange={e=>setName(e.target.value)} minLength={2} maxLength={120} required/>
 <label htmlFor="oauth-redirect">OAuth callback URL (HTTPS)</label><input id="oauth-redirect" type="url" value={redirectUri} onChange={e=>setRedirectUri(e.target.value)} placeholder="https://your-app.example.com/oauth/callback" required/><label>Allowed scopes</label><div className="oauth-scope-list">{choices.map(scope=><label key={scope}><input type="checkbox" checked={scopes.includes(scope)} onChange={e=>setScopes(old=>e.target.checked?[...old,scope]:old.filter(x=>x!==scope))}/>{scope}</label>)}</div>
 <button className="primary-button" disabled={busy||!scopes.length||!redirectUri.trim()}>{busy?"Creating…":"Register OAuth client"}</button></form>
 {secret&&<div className="secret-reveal"><strong>Copy client secret now</strong><code>{secret}</code><button className="secondary-button" onClick={()=>navigator.clipboard?.writeText(secret)}>Copy</button><button className="secondary-button" onClick={()=>setSecret("")}>Dismiss</button></div>}
 <p className="status" role="status" aria-live="polite">{message}</p>
 <div className="developer-list">{clients.map(c=><div className="developer-list-row" key={c.client_id}><div><strong>{c.name}</strong><small>{c.client_id} · {c.status} · {(c.scopes||[]).join(", ")}</small></div>
 {c.status==="active"&&<div className="oauth-actions"><button className="secondary-button" onClick={()=>void rotate(c.client_id)}>Rotate secret</button><button className="secondary-button danger-button" onClick={()=>void revoke(c.client_id)}>Revoke</button></div>}</div>)}
 {!clients.length&&<p className="muted">No OAuth clients registered.</p>}</div>
 <h3>Recent security events</h3><div className="developer-list">{events.map(e=><div className="developer-list-row" key={e.audit_id}><div><strong>{e.event_type}</strong><small>{e.resource_type} · {e.resource_id||"—"} · {new Date(e.created_at).toLocaleString()}</small></div></div>)}
 {!events.length&&<p className="muted">No security audit events recorded.</p>}</div>
 </section>;
}
