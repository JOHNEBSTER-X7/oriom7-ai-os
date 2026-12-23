"use client";
import {useEffect,useState} from "react";

type Org={org_id:string;name:string};
type Provider={provider_key:string;name:string;provider_type:string};
type Enabled={provider_key:string;provider_type:string;enabled:boolean;billing_currency:string};
type ModelRow={provider_key:string;model_id:string;task_type:string;requests:number;successful_requests:number;input_tokens:number;output_tokens:number;cost_microusd:number;average_latency_ms:number|null};
type Summary={summary:{requests:number;successful_requests:number;input_tokens:number;output_tokens:number;cached_input_tokens:number;cost_microusd:number;average_latency_ms:number|null};by_model:ModelRow[];cost_usd:number;success_rate:number|null};
type RateCard={rate_id:string;provider_key:string;model_id:string;currency:string;input_cost_per_million:number;output_cost_per_million:number;source_label:string;effective_from:string};
type Invoice={invoice_id:string;provider_key:string;external_invoice_id:string;currency:string;invoice_total_minor:number;status:string;line_count:number;matched_lines:number};
async function api<T>(path:string,init?:RequestInit):Promise<T>{
 const response=await fetch(path,{...init,credentials:"same-origin",cache:"no-store",headers:{Accept:"application/json",...(init?.body?{"Content-Type":"application/json"}:{}),...init?.headers}});
 const data=await response.json().catch(()=>({})); if(!response.ok) throw new Error(data?.detail?.code||data?.error||`Request failed (${response.status})`); return data as T;
}
export default function AIModelEconomicsDashboard(){
 const [orgs,setOrgs]=useState<Org[]>([]),[orgId,setOrgId]=useState("");
 const [catalogue,setCatalogue]=useState<Provider[]>([]),[enabled,setEnabled]=useState<Enabled[]>([]);
 const [summary,setSummary]=useState<Summary|null>(null),[providerKey,setProviderKey]=useState("openai");
 const [model,setModel]=useState(""),[input,setInput]=useState("0"),[output,setOutput]=useState("0"),[requests,setRequests]=useState("1"),[cost,setCost]=useState("0"),[task,setTask]=useState("text");
 const [message,setMessage]=useState("Loading AI economics workspace…"),[busy,setBusy]=useState(false);
 const [rates,setRates]=useState<RateCard[]>([]),[invoices,setInvoices]=useState<Invoice[]>([]);
 const [rateModel,setRateModel]=useState(""),[rateInput,setRateInput]=useState(""),[rateOutput,setRateOutput]=useState(""),[rateSource,setRateSource]=useState("Provider published pricing");
 const [invoiceId,setInvoiceId]=useState(""),[invoiceCurrency,setInvoiceCurrency]=useState("USD"),[invoiceMinor,setInvoiceMinor]=useState(""),[invoiceModel,setInvoiceModel]=useState(""),[invoiceDesc,setInvoiceDesc]=useState("Model usage");
 async function load(id:string){
  if(!id)return;
  try{const [p,s,r,inv]=await Promise.all([api<{providers:Enabled[]}>(`/api/developer/ai-economics/organisations/${id}/providers`),api<Summary>(`/api/developer/ai-economics/organisations/${id}/summary`),api<{rate_cards:RateCard[]}>(`/api/developer/ai-economics/organisations/${id}/rate-cards`),api<{invoices:Invoice[]}>(`/api/developer/ai-economics/organisations/${id}/invoices`)]);
   setEnabled(p.providers||[]);setSummary(s);setRates(r.rate_cards||[]);setInvoices(inv.invoices||[]);setMessage("AI economics workspace loaded.");
  }catch(e){setMessage(e instanceof Error?e.message:"Could not load AI economics data.");}
 }
 useEffect(()=>{api<{organisations:Org[]}>("/api/developer/enterprise/organisations").then(r=>{setOrgs(r.organisations||[]);if(r.organisations?.[0])setOrgId(r.organisations[0].org_id);else setMessage("Create an ORIOM7 organisation first.");}).catch(e=>setMessage(e instanceof Error?e.message:"Sign in to continue."));
 api<{providers:Provider[]}>("/api/developer/ai-economics/catalogue").then(r=>{setCatalogue(r.providers||[]);}).catch(()=>setMessage("Provider catalogue unavailable."));},[]);
 useEffect(()=>{if(orgId)void load(orgId);},[orgId]);
 async function enable(){
  const p=catalogue.find(x=>x.provider_key===providerKey);if(!p||!orgId)return;setBusy(true);
  try{await api(`/api/developer/ai-economics/organisations/${orgId}/providers`,{method:"POST",body:JSON.stringify({provider_key:p.provider_key,provider_type:p.provider_type,billing_currency:"USD"})});await load(orgId);setMessage(`${p.name} enabled for tracking. Connect credentials in your secure runtime; do not enter secrets here.`);}
  catch(e){setMessage(e instanceof Error?e.message:"Could not enable provider.");}finally{setBusy(false);}
 }
 async function record(e:React.FormEvent){
  e.preventDefault();if(!orgId)return;setBusy(true);
  try{await api(`/api/developer/ai-economics/organisations/${orgId}/usage`,{method:"POST",body:JSON.stringify({provider_key:providerKey,model_id:model,task_type:task,request_count:Number(requests),successful_requests:Number(requests),input_tokens:Number(input),output_tokens:Number(output),cost_microusd:Math.round(Number(cost)*1000000),cost_source:"manual"})});await load(orgId);setMessage("Usage record saved.");}
  catch(e){setMessage(e instanceof Error?e.message:"Could not record usage.");}finally{setBusy(false);}
 }

 async function saveRate(e:React.FormEvent){
  e.preventDefault();if(!orgId)return;setBusy(true);
  try{await api(`/api/developer/ai-economics/organisations/${orgId}/rate-cards`,{method:"POST",body:JSON.stringify({provider_key:providerKey,model_id:rateModel,currency:"USD",input_cost_per_million:Number(rateInput),output_cost_per_million:Number(rateOutput),effective_from:new Date().toISOString(),source_label:rateSource})});await load(orgId);setMessage("Dated rate card saved. It will be used for matching unpriced model usage.");}
  catch(e){setMessage(e instanceof Error?e.message:"Could not save rate card.");}finally{setBusy(false);}
 }
 async function importInvoice(e:React.FormEvent){
  e.preventDefault();if(!orgId)return;setBusy(true);
  try{await api(`/api/developer/ai-economics/organisations/${orgId}/invoices/import`,{method:"POST",body:JSON.stringify({provider_key:providerKey,external_invoice_id:invoiceId,currency:invoiceCurrency,invoice_total_minor:Number(invoiceMinor),invoice_date:new Date().toISOString().slice(0,10),invoice_period_start:new Date().toISOString().slice(0,10),invoice_period_end:new Date().toISOString().slice(0,10),lines:[{description:invoiceDesc,model_id:invoiceModel,amount_minor:Number(invoiceMinor)}]})});await load(orgId);setMessage("Invoice imported. Run reconciliation to compare it with recorded usage.");}
  catch(e){setMessage(e instanceof Error?e.message:"Could not import invoice.");}finally{setBusy(false);}
 }
 async function reconcile(id:string){
  if(!orgId)return;setBusy(true);
  try{const result=await api<{status:string;matched_lines:number;total_lines:number}>(`/api/developer/ai-economics/organisations/${orgId}/invoices/${id}/reconcile`,{method:"POST"});await load(orgId);setMessage(`Invoice reconciliation: ${result.status} (${result.matched_lines}/${result.total_lines} lines matched).`);}
  catch(e){setMessage(e instanceof Error?e.message:"Could not reconcile invoice.");}finally{setBusy(false);}
 }
 const usd=(micros:number)=>new Intl.NumberFormat(undefined,{style:"currency",currency:"USD",maximumFractionDigits:4}).format(micros/1e6);
 return <div className="developer-content">
  <section className="developer-intro"><p className="eyebrow">ORIOM7 · MODEL COST & PROFITABILITY</p><h1>AI Model Economics</h1><p>Compare providers and models, record consumption, and measure inference cost, reliability and latency. Provider credentials are never collected in this dashboard.</p></section>
  <section className="developer-toolbar"><label htmlFor="economics-org">Organisation</label><select id="economics-org" value={orgId} onChange={e=>setOrgId(e.target.value)}>{orgs.map(o=><option key={o.org_id} value={o.org_id}>{o.name}</option>)}</select></section>
  <p className="status" role="status" aria-live="polite">{message}</p>
  {summary&&<section className="developer-metrics">
   <article className="developer-card"><span className="muted">Recorded AI spend</span><strong>{usd(summary.summary.cost_microusd)}</strong><small>Ledger-reported / manually imported</small></article>
   <article className="developer-card"><span className="muted">Requests</span><strong>{summary.summary.requests.toLocaleString()}</strong><small>{summary.summary.successful_requests.toLocaleString()} successful</small></article>
   <article className="developer-card"><span className="muted">Token volume</span><strong>{(summary.summary.input_tokens+summary.summary.output_tokens).toLocaleString()}</strong><small>Input + output tokens</small></article>
   <article className="developer-card"><span className="muted">Average latency</span><strong>{summary.summary.average_latency_ms==null?"—":`${Math.round(summary.summary.average_latency_ms)} ms`}</strong><small>Only records with latency supplied</small></article>
  </section>}
  <section className="developer-panel"><div className="developer-panel-heading"><div><p className="eyebrow">PROVIDER CATALOGUE</p><h2>Enable a provider for tracking</h2></div></div>
   <div className="developer-webhook-form"><label htmlFor="provider-select">Provider / platform</label><select id="provider-select" value={providerKey} onChange={e=>setProviderKey(e.target.value)}>{catalogue.map(p=><option key={p.provider_key} value={p.provider_key}>{p.name} · {p.provider_type.replaceAll("_"," ")}</option>)}</select><button className="primary-button" onClick={enable} disabled={busy||!orgId}>Enable provider</button></div>
   <div className="developer-list">{enabled.map(p=><div className="developer-list-row" key={p.provider_key}><div><strong>{catalogue.find(c=>c.provider_key===p.provider_key)?.name||p.provider_key}</strong><small>{p.provider_type.replaceAll("_"," ")} · {p.billing_currency}</small></div><span className="muted">{p.enabled?"Enabled":"Disabled"}</span></div>)}{!enabled.length&&<p className="muted">No providers enabled yet.</p>}</div>
  </section>
  <section className="developer-panel"><div className="developer-panel-heading"><div><p className="eyebrow">USAGE LEDGER</p><h2>Record provider usage</h2></div></div>
   <form className="developer-webhook-form" onSubmit={record}>
    <label htmlFor="usage-provider">Enabled provider</label><select id="usage-provider" value={providerKey} onChange={e=>setProviderKey(e.target.value)}>{enabled.map(p=><option key={p.provider_key} value={p.provider_key}>{p.provider_key}</option>)}</select>
    <label htmlFor="usage-model">Model identifier</label><input id="usage-model" value={model} onChange={e=>setModel(e.target.value)} placeholder="e.g. model-name-or-version" required minLength={1}/>
    <label htmlFor="usage-task">Task type</label><select id="usage-task" value={task} onChange={e=>setTask(e.target.value)}>{["text","embedding","image","audio","video","rerank","agent","other"].map(t=><option key={t}>{t}</option>)}</select>
    <label htmlFor="usage-requests">Requests</label><input id="usage-requests" type="number" min="0" value={requests} onChange={e=>setRequests(e.target.value)}/>
    <label htmlFor="usage-input">Input tokens</label><input id="usage-input" type="number" min="0" value={input} onChange={e=>setInput(e.target.value)}/>
    <label htmlFor="usage-output">Output tokens</label><input id="usage-output" type="number" min="0" value={output} onChange={e=>setOutput(e.target.value)}/>
    <label htmlFor="usage-cost">Recorded cost (USD)</label><input id="usage-cost" type="number" min="0" step="0.000001" value={cost} onChange={e=>setCost(e.target.value)}/>
    <button className="primary-button" disabled={busy||!enabled.some(p=>p.provider_key===providerKey)}>Save usage record</button>
   </form>
  </section>
  <section className="developer-panel"><div className="developer-panel-heading"><div><p className="eyebrow">MODEL-LEVEL ECONOMICS</p><h2>Spend by provider and model</h2></div></div>
   <div className="developer-list">{summary?.by_model.map((r,i)=><div className="developer-list-row" key={i}><div><strong>{r.provider_key} · {r.model_id}</strong><small>{r.task_type} · {r.requests.toLocaleString()} requests · {(r.input_tokens+r.output_tokens).toLocaleString()} tokens</small></div><span className="muted">{usd(r.cost_microusd)}</span></div>)}{!summary?.by_model.length&&<p className="muted">No model usage records yet.</p>}</div>
  </section>

  <section className="developer-panel"><div className="developer-panel-heading"><div><p className="eyebrow">PRICING INTELLIGENCE</p><h2>Register a dated model rate card</h2></div></div>
   <form className="developer-webhook-form" onSubmit={saveRate}>
    <label htmlFor="rate-provider">Provider</label><select id="rate-provider" value={providerKey} onChange={e=>setProviderKey(e.target.value)}>{catalogue.map(p=><option key={p.provider_key} value={p.provider_key}>{p.name}</option>)}</select>
    <label htmlFor="rate-model">Exact model identifier</label><input id="rate-model" value={rateModel} onChange={e=>setRateModel(e.target.value)} required/>
    <label htmlFor="rate-input">Input USD per million tokens</label><input id="rate-input" type="number" min="0" step="0.00000001" value={rateInput} onChange={e=>setRateInput(e.target.value)} required/>
    <label htmlFor="rate-output">Output USD per million tokens</label><input id="rate-output" type="number" min="0" step="0.00000001" value={rateOutput} onChange={e=>setRateOutput(e.target.value)} required/>
    <label htmlFor="rate-source">Pricing source</label><input id="rate-source" value={rateSource} onChange={e=>setRateSource(e.target.value)} required/>
    <button className="primary-button" disabled={busy||!orgId}>Save rate card</button>
   </form>
   <div className="developer-list">{rates.map(r=><div className="developer-list-row" key={r.rate_id}><div><strong>{r.provider_key} · {r.model_id}</strong><small>Input ${r.input_cost_per_million} / 1M · Output ${r.output_cost_per_million} / 1M · {r.source_label}</small></div><span className="muted">{r.currency}</span></div>)}{!rates.length&&<p className="muted">No dated pricing snapshots recorded.</p>}</div>
  </section>
  <section className="developer-panel"><div className="developer-panel-heading"><div><p className="eyebrow">BILLING CONTROL</p><h2>Import and reconcile provider invoices</h2></div></div>
   <form className="developer-webhook-form" onSubmit={importInvoice}>
    <label htmlFor="invoice-provider">Provider</label><select id="invoice-provider" value={providerKey} onChange={e=>setProviderKey(e.target.value)}>{catalogue.map(p=><option key={p.provider_key} value={p.provider_key}>{p.name}</option>)}</select>
    <label htmlFor="invoice-id">External invoice ID</label><input id="invoice-id" value={invoiceId} onChange={e=>setInvoiceId(e.target.value)} required/>
    <label htmlFor="invoice-currency">Currency</label><select id="invoice-currency" value={invoiceCurrency} onChange={e=>setInvoiceCurrency(e.target.value)}><option>USD</option><option>GBP</option><option>EUR</option></select>
    <label htmlFor="invoice-amount">Invoice line total in minor units (e.g. cents)</label><input id="invoice-amount" type="number" min="0" value={invoiceMinor} onChange={e=>setInvoiceMinor(e.target.value)} required/>
    <label htmlFor="invoice-model">Model identifier</label><input id="invoice-model" value={invoiceModel} onChange={e=>setInvoiceModel(e.target.value)} required/>
    <label htmlFor="invoice-desc">Line description</label><input id="invoice-desc" value={invoiceDesc} onChange={e=>setInvoiceDesc(e.target.value)}/>
    <button className="primary-button" disabled={busy||!orgId}>Import invoice line</button>
   </form>
   <div className="developer-list">{invoices.map(inv=><div className="developer-list-row" key={inv.invoice_id}><div><strong>{inv.provider_key} · {inv.external_invoice_id}</strong><small>{inv.currency} {inv.invoice_total_minor} minor units · {inv.matched_lines}/{inv.line_count} matched</small></div><div><span className="muted">{inv.status}</span> <button className="secondary-button" disabled={busy} onClick={()=>reconcile(inv.invoice_id)}>Reconcile</button></div></div>)}{!invoices.length&&<p className="muted">No invoices imported.</p>}</div>
   <p className="note">The current form imports one invoice line and uses today as its invoice period. For historical invoices or multiple lines, use the structured API. Reconciliation currently supports USD matching; other currencies require FX conversion.</p>
  </section>
  <p className="note">The catalogue is a provider discovery list, not a guarantee of live connectivity. Pricing snapshots require a sourced effective date; invoice import is structured and reconciliation has currency and matching limitations. No provider secrets should be stored in ORIOM7 application tables.</p>
 </div>;
}
