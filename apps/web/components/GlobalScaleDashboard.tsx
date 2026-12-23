"use client";

import { useEffect, useState } from "react";

type Org = { org_id: string; name: string };
type Scenario = {
  scenario_id: string; name: string; metric: string; currency: string;
  baseline_amount: string; target_amount: string; horizon_years: number;
  status: string; baseline_date: string; target_date: string;
};
type Calculation = { required_cagr_percent: string | null; gap: string; status: string; warning: string };

const metrics = [
  ["arr", "ARR"], ["revenue", "Recognised revenue"], ["bookings", "Bookings"],
  ["gmv", "GMV"], ["market_capitalisation", "Market capitalisation"],
  ["enterprise_value", "Enterprise value"], ["aum", "AUM"],
  ["balance_sheet_assets", "Balance-sheet assets"], ["economic_value", "Economic value"]
];

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, { ...init, credentials: "same-origin", cache: "no-store",
    headers: { Accept: "application/json", ...(init?.body ? { "Content-Type": "application/json" } : {}), ...init?.headers } });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data?.detail?.message || data?.detail?.code || data?.error || `Request failed (${response.status})`);
  return data as T;
}

export default function GlobalScaleDashboard() {
  const [orgs, setOrgs] = useState<Org[]>([]);
  const [orgId, setOrgId] = useState("");
  const [scenarios, setScenarios] = useState<Scenario[]>([]);
  const [name, setName] = useState("Global scale scenario");
  const [metric, setMetric] = useState("revenue");
  const [baseline, setBaseline] = useState("1000000");
  const [target, setTarget] = useState("100000000000");
  const [years, setYears] = useState("20");
  const [baselineDate, setBaselineDate] = useState("2026-12-23");
  const [targetDate, setTargetDate] = useState("2046-12-23");
  const [message, setMessage] = useState("Loading your ORIOM7 organisations…");
  const [busy, setBusy] = useState(false);
  const [lastCalculation, setLastCalculation] = useState<Calculation | null>(null);

  async function load(id: string) {
    if (!id) return;
    try {
      const result = await api<{ scenarios: Scenario[] }>(`/api/developer/global-scale/organisations/${id}/scenarios`);
      setScenarios(result.scenarios || []);
      setMessage("Scenario workspace loaded.");
    } catch (error) { setMessage(error instanceof Error ? error.message : "Could not load scenarios."); }
  }

  useEffect(() => {
    api<{ organisations: Org[] }>("/api/developer/enterprise/organisations")
      .then(result => {
        const list = result.organisations || [];
        setOrgs(list);
        if (list[0]) setOrgId(list[0].org_id);
        else setMessage("Create an ORIOM7 organisation before creating scenarios.");
      })
      .catch(error => setMessage(error instanceof Error ? error.message : "Sign in to continue."));
  }, []);
  useEffect(() => { if (orgId) void load(orgId); }, [orgId]);

  async function create(event: React.FormEvent) {
    event.preventDefault();
    if (!orgId) return;
    setBusy(true); setMessage("Calculating and saving scenario…");
    try {
      const result = await api<{ scenario: Scenario; calculation: Calculation }>(
        `/api/developer/global-scale/organisations/${orgId}/scenarios`,
        { method: "POST", body: JSON.stringify({
          name, metric, currency: "USD", baseline_amount: baseline,
          target_amount: target, horizon_years: Number(years),
          baseline_date: baselineDate, target_date: targetDate, assumptions: {}
        }) });
      setLastCalculation(result.calculation);
      await load(orgId);
      setMessage("Scenario saved. Results are mathematical scenario outputs, not forecasts.");
    } catch (error) { setMessage(error instanceof Error ? error.message : "Could not save scenario."); }
    finally { setBusy(false); }
  }

  return (
    <div className="developer-content">
      <section className="developer-intro">
        <p className="eyebrow">ORIOM7 · STRATEGIC INTELLIGENCE</p>
        <h1>Global Scale Engine</h1>
        <p>Model ambitious growth horizons with explicit metric definitions, transparent assumptions and mathematical scenario paths.</p>
      </section>
      <section className="developer-toolbar">
        <label htmlFor="scale-org">Organisation</label>
        <select id="scale-org" value={orgId} onChange={event => setOrgId(event.target.value)} disabled={!orgs.length}>
          {orgs.map(org => <option key={org.org_id} value={org.org_id}>{org.name}</option>)}
        </select>
      </section>
      <p className="status" role="status" aria-live="polite">{message}</p>
      <section className="developer-panel">
        <div className="developer-panel-heading"><div><p className="eyebrow">SCENARIO BUILDER</p><h2>Create a scale scenario</h2></div></div>
        <form className="developer-webhook-form" onSubmit={create}>
          <label htmlFor="scenario-name">Scenario name</label>
          <input id="scenario-name" value={name} onChange={e => setName(e.target.value)} minLength={2} maxLength={160} required />
          <label htmlFor="scenario-metric">Metric (kept separate from other measures)</label>
          <select id="scenario-metric" value={metric} onChange={e => setMetric(e.target.value)}>
            {metrics.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
          <label htmlFor="scenario-baseline">Verified baseline (USD)</label>
          <input id="scenario-baseline" type="number" min="0" step="0.01" value={baseline} onChange={e => setBaseline(e.target.value)} required />
          <label htmlFor="scenario-target">Target (USD)</label>
          <input id="scenario-target" type="number" min="0.01" step="0.01" value={target} onChange={e => setTarget(e.target.value)} required />
          <label htmlFor="scenario-years">Horizon (years)</label>
          <input id="scenario-years" type="number" min="1" max="100" value={years} onChange={e => setYears(e.target.value)} required />
          <label htmlFor="baseline-date">Baseline date</label>
          <input id="baseline-date" type="date" value={baselineDate} onChange={e => setBaselineDate(e.target.value)} required />
          <label htmlFor="target-date">Target date</label>
          <input id="target-date" type="date" value={targetDate} onChange={e => setTargetDate(e.target.value)} required />
          <button className="primary-button" disabled={busy || !orgId}>Calculate and save scenario</button>
        </form>
        {lastCalculation && <div className="secret-reveal">
          <strong>Scenario calculation</strong>
          <p>Target gap: ${Number(lastCalculation.gap).toLocaleString("en-US")}</p>
          <p>Required CAGR: {lastCalculation.required_cagr_percent === null ? "Not calculable until a non-zero baseline is supplied." : `${lastCalculation.required_cagr_percent}%`}</p>
          <small>{lastCalculation.warning}</small>
        </div>}
      </section>
      <section className="developer-panel">
        <div className="developer-panel-heading"><div><p className="eyebrow">SAVED MODELS</p><h2>Scenario portfolio</h2></div></div>
        {scenarios.length ? <div className="developer-list">{scenarios.map(item => <div className="developer-list-row" key={item.scenario_id}>
          <div><strong>{item.name}</strong><small>{item.metric.replaceAll("_", " ")} · {item.currency} · {item.horizon_years} years</small></div>
          <span className="muted">{item.status}</span>
        </div>)}</div> : <p className="muted">No scenarios saved yet.</p>}
      </section>
      <p className="note">Scenario outputs are not forecasts, feasibility assessments, valuation opinions or guarantees. Actuals must be verified and reconciled to appropriate source systems before being presented as performance.</p>
    </div>
  );
}
