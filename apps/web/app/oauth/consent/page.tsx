"use client";
import {Suspense,useEffect,useMemo,useState} from "react";
import {useSearchParams} from "next/navigation";
type Details={application:string;client_id:string;redirect_uri:string;response_type:string;scope:string;state:string;code_challenge:string;code_challenge_method:string;request_token:string;consent_required:boolean};
function OAuthConsentContent(){
 const params=useSearchParams();const [details,setDetails]=useState<Details|null>(null);const [error,setError]=useState("");const [busy,setBusy]=useState(false);
 const query=useMemo(()=>new URLSearchParams(params.toString()),[params]);
 useEffect(()=>{let active=true;fetch("/api/developer/oauth/authorize?"+query.toString(),{credentials:"same-origin",cache:"no-store"})
  .then(async r=>{const d=await r.json();if(!r.ok)throw new Error(d?.detail?.code||d?.error||"Unable to validate application request.");if(active)setDetails(d);})
  .catch(e=>{if(active)setError(e instanceof Error?e.message:"Unable to load consent request.");});
  return()=>{active=false;};},[query]);
 async function decide(approved:boolean){if(!details)return;setBusy(true);setError("");
  try{const r=await fetch("/api/developer/oauth/authorize/consent",{method:"POST",credentials:"same-origin",cache:"no-store",headers:{"Content-Type":"application/json","Accept":"application/json"},body:JSON.stringify({client_id:details.client_id,redirect_uri:details.redirect_uri,response_type:details.response_type,scope:details.scope,state:details.state,code_challenge:details.code_challenge,code_challenge_method:details.code_challenge_method,request_token:details.request_token,approved})});
   const d=await r.json();if(!r.ok)throw new Error(d?.detail?.code||d?.error||"Consent could not be processed.");
   if(typeof d.redirect_to!=="string")throw new Error("The authorisation server returned no redirect target.");
   window.location.assign(d.redirect_to);
  }catch(e){setError(e instanceof Error?e.message:"Consent could not be processed.");setBusy(false);}
 }
 return <main className="oauth-consent-shell"><section className="developer-panel oauth-consent-card">
  <p className="eyebrow">ORIOM7 ACCOUNT SECURITY</p><h1>Authorise application</h1>
  {error&&<p className="status" role="alert">{error}</p>}
  {!details&&!error&&<p>Checking the application request…</p>}
  {details&&<><p><strong>{details.application}</strong> is requesting access to your ORIOM7 account.</p>
   <h2>Permissions requested</h2><ul>{details.scope.split(" ").map(x=><li key={x}><code>{x}</code></li>)}</ul>
   <p className="note">Only approve applications you trust. You can revoke access later from your organisation's OAuth application settings. This permission currently allows access to approved prompt catalogue resources.</p>
   <div className="oauth-consent-actions"><button className="primary-button" disabled={busy} onClick={()=>void decide(true)}>{busy?"Processing…":"Approve access"}</button><button className="secondary-button" disabled={busy} onClick={()=>void decide(false)}>Deny</button></div>
  </>}
 </section></main>;
}

export default function OAuthConsentPage(){return <Suspense fallback={<main className="oauth-consent-shell"><p>Loading secure authorisation…</p></main>}><OAuthConsentContent/></Suspense>;}
