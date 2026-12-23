"use client";

import { useEffect, useState } from "react";

type Org = { org_id: string; name: string };
type Unit = { unit_id: string; name: string; sector: string; business_model: string; status: string; currency: string; baseline_revenue: string; target_revenue: string };
type Market = { market_entry_id: string; unit_id: string; country_code: string; industry: string; tam: string; sam: string; som: string; currency: string; status: string };
type Capacity = { capacity_plan_id: string; unit_id: string; name: string; target_date: string; workforce_fte: number; annual_transaction_capacity: number; capex_required: string; currency: string; status: string };
type Overview = { business_units: { business_units: number; active_units: number; sectors: number }; markets: { market_entries: number; countries: number; active_markets: number }; capacity: { capacity_plans: number; planned_workforce_fte: number; annual_transaction_capacity: number } };

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, { ...init, credentials: "same-origin", cache: "no-store",
    headers: { Accept: "application/json", ...(init?.body ? { "Content-Type": "application/json" } : {}), ...init?.headers } });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data?.detail?.message || data?.detail?.code || data?.error || `Request failed (${response.status})`);
  return data as T;
}

export default function GlobalPortfolioDashboard() {
  const [orgs, setOrgs] = useState<Org[]>([]);
  const [orgId, setOrgId] = useState("");
  const [units, setUnits] = useState<Unit[]>([]);
  const [selectedUnitId, setSelectedUnitId] = useState("");
  const [markets, setMarkets] = useState<Market[]>([]);
  const [capacity, setCapacity] = useState<Capacity[]>([]);
  const [overview, setOverview] = useState<Overview | null>(null);
  const [message, setMessage] = useState("Loading organisation…");
  const [busy, setBusy] = useState(false);
  const [unitName, setUnitName] = useState("");
  const [sector, setSector] = useState("");
  const [model, setModel] = useState("saas");
  const [country, setCountry] = useState("GB");
  const [industry, setIndustry] = useState("");
  const [tam, setTam] = useState("1000000000");
  const [sam, setSam] = useState("100000000");
  const [som, setSom] = useState("10000000");
  const [capacityName, setCapacityName] = useState("");
  const [targetDate, setTargetDate] = useState("2030-12-31");
  const [fte, setFte] = useState("10");
  const [transactions, setTransactions] = useState("100000");

  async function load(id: string) {
    if (!id) return;
    try {
      const [u, m, c, o] = await Promise.all([
        api<{business_units: Unit[]}>(`/api/developer/global-scale/organisations/${id}/business-units`),
        api<{market_entries: Market[]}>(`/api/developer/global-scale/organisations/${id}/markets`),
        api<{capacity_plans: Capacity[]}>(`/api/developer/global-scale/organisations/${id}/capacity-plans`),
        api<Overview>(`/api/developer/global-scale/organisations/${id}/portfolio-overview`)
      ]);
      setUnits(u.business_units || []); setSelectedUnitId(current => current || u.business_units?.[0]?.unit_id || ""); setMarkets(m.market_entries || []);
      setCapacity(c.capacity_plans || []); setOverview(o); setMessage("Portfolio workspace loaded.");
    } catch (error) { setMessage(error instanceof Error ? error.message : "Could not load portfolio data."); }
  }

  useEffect(() => {
    api<{organisations: Org[]}>("/api/developer/enterprise/organisations").then(result => {
      const list = result.organisations || []; setOrgs(list);
      if (list[0]) setOrgId(list[0].org_id);
      else setMessage("Create an ORIOM7 organisation first.");
    }).catch(error => setMessage(error instanceof Error ? error.message : "Sign in to continue."));
  }, []);
  useEffect(() => { if (orgId) void load(orgId); }, [orgId]);

  async function submit(event: React.FormEvent, path: string, body: object, success: string) {
    event.preventDefault(); if (!orgId) return;
    setBusy(true);
    try {
      await api(`/api/developer/global-scale/organisations/${orgId}/${path}`, { method: "POST", body: JSON.stringify(body) });
      setMessage(success); await load(orgId);
    } catch (error) { setMessage(error instanceof Error ? error.message : "Could not save planning record."); }
    finally { setBusy(false); }
  }

  return <div className="developer-content">
    <section className="developer-intro">
      <p className="eyebrow">ORIOM7 · GLOBAL ECONOMIC INTELLIGENCE</p>
      <h1>Portfolio & expansion planner</h1>
      <p>Structure business units, map country and industry opportunities, and record the capacity needed to deliver expansion.</p>
    </section>
    <section className="developer-toolbar">
      <label htmlFor="portfolio-org">Organisation</label>
      <select id="portfolio-org" value={orgId} onChange={e => setOrgId(e.target.value)} disabled={!orgs.length}>
        {orgs.map(org => <option key={org.org_id} value={org.org_id}>{org.name}</option>)}
      </select>
    </section>
    <p className="status" role="status" aria-live="polite">{message}</p>
    {overview && <section className="developer-metrics">
      <article className="developer-card"><span className="muted">Business units</span><strong>{overview.business_units.business_units}</strong><small>{overview.business_units.active_units} active · {overview.business_units.sectors} sectors</small></article>
      <article className="developer-card"><span className="muted">Market entries</span><strong>{overview.markets.market_entries}</strong><small>{overview.markets.countries} countries · {overview.markets.active_markets} active</small></article>
      <article className="developer-card"><span className="muted">Capacity plans</span><strong>{overview.capacity.capacity_plans}</strong><small>{overview.capacity.planned_workforce_fte.toLocaleString()} planned FTE</small></article>
      <article className="developer-card"><span className="muted">Transaction capacity</span><strong>{overview.capacity.annual_transaction_capacity.toLocaleString()}</strong><small>Annual planned capacity</small></article>
    </section>}
    <section className="developer-panel">
      <div className="developer-panel-heading"><div><p className="eyebrow">PORTFOLIO STRUCTURE</p><h2>Add a business unit</h2></div></div>
      <form className="developer-webhook-form" onSubmit={e => submit(e, "business-units", {name:unitName,sector,business_model:model,currency:"USD",baseline_revenue:"0",target_revenue:"0",status:"planned"}, "Business unit created.")}>
        <label htmlFor="unit-name">Business unit name</label><input id="unit-name" value={unitName} onChange={e=>setUnitName(e.target.value)} minLength={2} required />
        <label htmlFor="unit-sector">Industry / sector</label><input id="unit-sector" value={sector} onChange={e=>setSector(e.target.value)} minLength={2} required />
        <label htmlFor="unit-model">Business model</label><select id="unit-model" value={model} onChange={e=>setModel(e.target.value)}>
          {["saas","usage_based","marketplace","payments","licensing","services","manufacturing","infrastructure","other"].map(x=><option key={x} value={x}>{x.replaceAll("_"," ")}</option>)}
        </select>
        <button className="primary-button" disabled={busy || !orgId}>Add business unit</button>
      </form>
      <div className="developer-list">{units.map(u=><div className="developer-list-row" key={u.unit_id}><div><strong>{u.name}</strong><small>{u.sector} · {u.business_model.replaceAll("_"," ")}</small></div><span className="muted">{u.status}</span></div>)}
        {!units.length && <p className="muted">No business units created.</p>}</div>
    </section>
    <section className="developer-panel">
      <div className="developer-panel-heading"><div><p className="eyebrow">MARKET EXPANSION</p><h2>Map a country and industry opportunity</h2></div></div>
      {!units.length ? <p className="muted">Create a business unit before adding a market.</p> : <form className="developer-webhook-form" onSubmit={e=>submit(e,"markets",{unit_id:selectedUnitId,country_code:country,industry,tam,sam,som,currency:"USD",target_penetration_percent:"0",status:"research",assumptions:{}}, "Market opportunity recorded.")}>
        <label htmlFor="market-unit">Business unit</label><select id="market-unit" value={selectedUnitId} onChange={e=>setSelectedUnitId(e.target.value)}>{units.map(u=><option key={u.unit_id} value={u.unit_id}>{u.name}</option>)}</select>
        <label htmlFor="market-country">Country code (ISO 3166-1 alpha-2)</label><input id="market-country" value={country} onChange={e=>setCountry(e.target.value.toUpperCase())} pattern="[A-Z]{2}" required />
        <label htmlFor="market-industry">Industry</label><input id="market-industry" value={industry} onChange={e=>setIndustry(e.target.value)} minLength={2} required />
        <label htmlFor="market-tam">TAM (USD)</label><input id="market-tam" type="number" min="0" value={tam} onChange={e=>setTam(e.target.value)} required />
        <label htmlFor="market-sam">SAM (USD)</label><input id="market-sam" type="number" min="0" value={sam} onChange={e=>setSam(e.target.value)} required />
        <label htmlFor="market-som">SOM (USD)</label><input id="market-som" type="number" min="0" value={som} onChange={e=>setSom(e.target.value)} required />
        <button className="primary-button" disabled={busy}>Add market opportunity</button>
      </form>}
      <div className="developer-list">{markets.map(m=><div className="developer-list-row" key={m.market_entry_id}><div><strong>{m.country_code} · {m.industry}</strong><small>TAM {Number(m.tam).toLocaleString()} · SAM {Number(m.sam).toLocaleString()} · SOM {Number(m.som).toLocaleString()} {m.currency}</small></div><span className="muted">{m.status}</span></div>)}
        {!markets.length && <p className="muted">No market entries recorded.</p>}</div>
    </section>
    <section className="developer-panel">
      <div className="developer-panel-heading"><div><p className="eyebrow">DELIVERY CAPACITY</p><h2>Plan operational capacity</h2></div></div>
      {!units.length ? <p className="muted">Create a business unit before adding capacity.</p> : <form className="developer-webhook-form" onSubmit={e=>submit(e,"capacity-plans",{unit_id:selectedUnitId,name:capacityName,target_date:targetDate,workforce_fte:Number(fte),annual_transaction_capacity:Number(transactions),currency:"USD",status:"proposed"}, "Capacity plan recorded.")}>
        <label htmlFor="capacity-unit">Business unit</label><select id="capacity-unit" value={selectedUnitId} onChange={e=>setSelectedUnitId(e.target.value)}>{units.map(u=><option key={u.unit_id} value={u.unit_id}>{u.name}</option>)}</select>
        <label htmlFor="capacity-name">Plan name</label><input id="capacity-name" value={capacityName} onChange={e=>setCapacityName(e.target.value)} minLength={2} required />
        <label htmlFor="capacity-date">Target date</label><input id="capacity-date" type="date" value={targetDate} onChange={e=>setTargetDate(e.target.value)} required />
        <label htmlFor="capacity-fte">Workforce (FTE)</label><input id="capacity-fte" type="number" min="0" value={fte} onChange={e=>setFte(e.target.value)} required />
        <label htmlFor="capacity-transactions">Annual transaction capacity</label><input id="capacity-transactions" type="number" min="0" value={transactions} onChange={e=>setTransactions(e.target.value)} required />
        <button className="primary-button" disabled={busy}>Save capacity plan</button>
      </form>}
      <div className="developer-list">{capacity.map(c=><div className="developer-list-row" key={c.capacity_plan_id}><div><strong>{c.name}</strong><small>{c.target_date} · {c.workforce_fte.toLocaleString()} FTE · {c.annual_transaction_capacity.toLocaleString()} transactions/year</small></div><span className="muted">{c.status}</span></div>)}
        {!capacity.length && <p className="muted">No capacity plans recorded.</p>}</div>
    </section>
    <p className="note">All market sizes, revenue targets and capacity figures are planning inputs. They are not independently verified market facts or actual operating performance. Currency totals are not combined.</p>
  </div>;
}
