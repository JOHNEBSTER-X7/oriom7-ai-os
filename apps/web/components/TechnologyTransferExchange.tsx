"use client";

import { useEffect, useState } from "react";

type Org = { org_id: string; name: string };
type MatchItem = { candidate_id: string; candidate_name: string; category: string; score: number; evidence_status: string; signals: { shared_technology_keywords: string[]; sector_match: boolean; geography_match: boolean; title_term_hits: string[] }; };
type CaseItem = {
  case_id: string; case_reference: string; title: string; summary: string;
  case_type: string; lifecycle_stage: string; evidence_status: string;
  target_market?: string | null; created_at: string;
};

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, { ...init, credentials: "same-origin", cache: "no-store",
    headers: { Accept: "application/json", ...(init?.body ? { "Content-Type": "application/json" } : {}), ...init?.headers } });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data?.detail?.message || data?.detail?.code || data?.error || `Request failed (${response.status})`);
  return data as T;
}

const types = [
  ["patent_licensing", "Patent licensing"], ["know_how_licensing", "Know-how licensing"],
  ["software_licensing", "Software licensing"], ["research_collaboration", "Research collaboration"],
  ["sponsored_research", "Sponsored research"], ["spinout", "University spinout"],
  ["joint_development", "Joint development"], ["technology_acquisition", "Technology acquisition"],
  ["other", "Other"]
];

export default function TechnologyTransferExchange() {
  const [orgs, setOrgs] = useState<Org[]>([]);
  const [orgId, setOrgId] = useState("");
  const [cases, setCases] = useState<CaseItem[]>([]);
  const [reference, setReference] = useState("GTT-001");
  const [title, setTitle] = useState("");
  const [summary, setSummary] = useState("");
  const [caseType, setCaseType] = useState("patent_licensing");
  const [keywords, setKeywords] = useState("");
  const [stageFilter, setStageFilter] = useState("");
  const [message, setMessage] = useState("Loading organisation workspace…");
  const [busy, setBusy] = useState(false);\n  const [matchResults, setMatchResults] = useState<Record<string, MatchItem[]>>({});\n  const [matchingCase, setMatchingCase] = useState("");

  async function load(id: string, stage = stageFilter) {
    if (!id) return;
    const query = stage ? `?lifecycle_stage=${encodeURIComponent(stage)}` : "";
    const result = await api<{ cases: CaseItem[] }>(`/api/developer/technology-intelligence/organisations/${id}/commercialisation-cases${query}`);
    setCases(result.cases || []);
  }

  useEffect(() => {
    api<{ organisations: Org[] }>("/api/developer/enterprise/organisations")
      .then(result => {
        const list = result.organisations || [];
        setOrgs(list);
        if (list[0]) setOrgId(list[0].org_id);
        else setMessage("Create an ORIOM7 organisation before opening commercialisation cases.");
      })
      .catch(error => setMessage(error instanceof Error ? error.message : "Sign in to continue."));
  }, []);

  useEffect(() => {
    if (orgId) load(orgId).then(() => setMessage("Commercialisation workspace loaded.")).catch(error => setMessage(error.message));
  }, [orgId]);

  async function findMatches(caseId: string) {\n    if (!orgId) return;\n    setMatchingCase(caseId);\n    try {\n      const result = await api<{ matches: MatchItem[] }>(`/api/developer/technology-intelligence/organisations/${orgId}/commercialisation-cases/${caseId}/matches`);\n      setMatchResults(current => ({ ...current, [caseId]: result.matches || [] }));\n      setMessage(`Screening returned ${(result.matches || []).length} candidate connections. Review evidence before contacting anyone.`);\n    } catch (error) { setMessage(error instanceof Error ? error.message : "Matching failed."); }\n    finally { setMatchingCase(""); }\n  }\n\n  async function create(event: React.FormEvent) {
    event.preventDefault();
    if (!orgId) return;
    setBusy(true); setMessage("Creating commercialisation case…");
    try {
      await api(`/api/developer/technology-intelligence/organisations/${orgId}/commercialisation-cases`, {
        method: "POST",
        body: JSON.stringify({
          case_reference: reference, title, summary, case_type: caseType,
          technology_keywords: keywords.split(",").map(value => value.trim()).filter(Boolean)
        })
      });
      setTitle(""); setSummary(""); setKeywords("");
      await load(orgId);
      setMessage("Case created. Rights, authority and availability still require verification.");
    } catch (error) { setMessage(error instanceof Error ? error.message : "Could not create case."); }
    finally { setBusy(false); }
  }

  return (
    <div className="developer-content">
      <section className="developer-intro">
        <p className="eyebrow">ORIOM7 · GLOBAL TECHNOLOGY & INNOVATION INTELLIGENCE</p>
        <h1>Technology Transfer Exchange</h1>
        <p>Move research discoveries and intellectual property through evidence-led institutional review, partner matching, licensing and commercialisation workflows.</p>
      </section>
      <section className="developer-toolbar">
        <label htmlFor="gtt-org">Organisation</label>
        <select id="gtt-org" value={orgId} onChange={event => setOrgId(event.target.value)} disabled={!orgs.length}>
          {orgs.map(org => <option key={org.org_id} value={org.org_id}>{org.name}</option>)}
        </select>
        <label htmlFor="gtt-stage">Lifecycle stage</label>
        <select id="gtt-stage" value={stageFilter} onChange={event => {
          setStageFilter(event.target.value);
          if (orgId) load(orgId, event.target.value).catch(error => setMessage(error.message));
        }}>
          <option value="">All stages</option>
          {["discovery","initial_screening","rights_review","institution_review","market_validation","partner_matching","term_development","diligence","approval","contracting","execution","post_agreement","completed","paused","declined","withdrawn"].map(stage =>
            <option key={stage} value={stage}>{stage.replaceAll("_", " ")}</option>)}
        </select>
      </section>
      <p className="status" role="status" aria-live="polite">{message}</p>
      <section className="developer-panel">
        <div className="developer-panel-heading"><div><p className="eyebrow">NEW COMMERCIALISATION CASE</p><h2>Register a research-to-market opportunity</h2></div></div>
        <form className="developer-webhook-form" onSubmit={create}>
          <label htmlFor="gtt-reference">Case reference</label>
          <input id="gtt-reference" value={reference} onChange={event => setReference(event.target.value)} minLength={3} maxLength={80} required />
          <label htmlFor="gtt-title">Technology or opportunity title</label>
          <input id="gtt-title" value={title} onChange={event => setTitle(event.target.value)} minLength={3} maxLength={240} required />
          <label htmlFor="gtt-type">Commercialisation pathway</label>
          <select id="gtt-type" value={caseType} onChange={event => setCaseType(event.target.value)}>
            {types.map(([value,label]) => <option key={value} value={value}>{label}</option>)}
          </select>
          <label htmlFor="gtt-summary">Research and commercialisation summary</label>
          <textarea id="gtt-summary" value={summary} onChange={event => setSummary(event.target.value)} minLength={10} maxLength={12000} rows={5} required />
          <label htmlFor="gtt-keywords">Technology keywords (comma-separated)</label>
          <input id="gtt-keywords" value={keywords} onChange={event => setKeywords(event.target.value)} placeholder="e.g. battery materials, membrane technology" />
          <button className="primary-button" disabled={busy || !orgId}>Create commercialisation case</button>
        </form>
      </section>
      <section className="developer-panel">
        <div className="developer-panel-heading"><div><p className="eyebrow">EXCHANGE PIPELINE</p><h2>Commercialisation cases</h2></div><span className="muted">{cases.length} shown</span></div>
        {cases.length ? <div className="developer-list">{cases.map(item => (
          <div className="developer-list-row" key={item.case_id}>
            <div><strong>{item.title}</strong><small>{item.case_reference} · {item.case_type.replaceAll("_"," ")} · {item.evidence_status}</small><small>{item.summary}</small></div>
            <div><span className="muted">{item.lifecycle_stage.replaceAll("_"," ")}</span><br /><button type="button" className="secondary-button" disabled={matchingCase === item.case_id} onClick={() => void findMatches(item.case_id)}>{matchingCase === item.case_id ? "Matching…" : "Find partner matches"}</button></div>\n            {matchResults[item.case_id] && <div className="developer-list">\n              {matchResults[item.case_id].length ? matchResults[item.case_id].map(match => <div className="developer-list-row" key={match.candidate_id}><div><strong>{match.candidate_name}</strong><small>{match.category.replaceAll("_"," ")} · Evidence: {match.evidence_status}</small><small>Score {match.score}/100 · Keywords: {match.signals.shared_technology_keywords.join(", ") || "none"} · Sector: {match.signals.sector_match ? "match" : "no"} · Geography: {match.signals.geography_match ? "match" : "no"}</small></div></div>) : <p className="muted">No matching candidate profiles in this organisation workspace.</p>}\n            </div>}
          </div>
        ))}</div> : <p className="muted">No cases match this view. Register a research discovery or clear the stage filter.</p>}
      </section>
      <p className="note">Candidate records are not verified licensing offers. Publication affiliations and patent register entries do not establish current ownership or authority to license. Evidence review, participant consent and institutional confirmation must be recorded before disclosure or transaction steps.</p>
    </div>
  );
}
