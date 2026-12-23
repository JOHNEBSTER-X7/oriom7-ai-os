"use client";

import { useEffect, useState } from "react";

type Org = { org_id: string; name: string };
type DiscoveryResult = { counts: { publications: number; research_institutions: number; ukri_research_records: number; patent_applications: number }; limitations?: { provider: string; code: string }[]; publications: { title?: string; doi?: string; url?: string }[]; research_institutions: { name?: string; id?: string }[]; };
type MatchItem = { candidate_id: string; candidate_name: string; category: string; score: number; evidence_status: string; signals: { shared_technology_keywords: string[]; sector_match: boolean; geography_match: boolean; title_term_hits: string[] }; };
type MarketplaceListing = { listing_id: string; title: string; summary: string; institution_name: string; country_code?: string; licensing_model: string; availability_status: string; field_of_use?: string; target_territories: string[]; };
type IPAsset = { ip_asset_id: string; title: string; asset_type: string; application_number?: string | null; jurisdiction?: string | null; legal_status: string; ownership_status: string; expiry_date?: string | null; };
type IPDemandMatch = { ip_asset: { id: string; title: string; legal_status_recorded: string; ownership_status_recorded: string }; demand_profile: { id: string; organisation_name: string; demand_type: string; evidence_status: string }; candidate_score: number; score_basis: { factor: string; keywords?: string[]; points: number }[]; verification_required: boolean };
type MonitorWatch = { watch_id: string; provider: string; status: string; cadence_hours: number; next_check_at: string; };
type PortfolioAssessment = { assessment: { assessment_id: string; assessed_at: string }; risk_score: number; risk_band: string; commercial_readiness_score: number; commercial_readiness_band: string; component_scores: { risk: Record<string, number>; commercial_readiness: Record<string, number> }; limitations: string[]; };
type MonitorEvent = { event_id: string; provider: string; event_type: string; severity: string; summary: string; detected_at: string; acknowledged_at?: string | null; };
type PatentSnapshot = { snapshot: { snapshot_id: string; retrieved_at: string }; portfolio_signals?: { assignment_record_count: number; parent_continuity_count: number; child_continuity_count: number; foreign_priority_count: number; classification_count: number }; signals?: { family_member_count: number; legal_event_count: number }; limitations: string[]; };
type Institution = { ror_id: string; institution_name: string; country_code?: string; city?: string; website_url?: string; institution_types: string[]; };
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
  const [busy, setBusy] = useState(false);
  const [matchResults, setMatchResults] = useState<Record<string, MatchItem[]>>({});
  const [matchingCase, setMatchingCase] = useState("");
  const [ipAssets, setIpAssets] = useState<IPAsset[]>([]);
  const [portfolioResults, setPortfolioResults] = useState<Record<string, PatentSnapshot>>({});
  const [portfolioBusy, setPortfolioBusy] = useState("");
  const [monitorWatches, setMonitorWatches] = useState<MonitorWatch[]>([]);
  const [monitorEvents, setMonitorEvents] = useState<MonitorEvent[]>([]);
  const [assessments, setAssessments] = useState<Record<string, PortfolioAssessment>>({});
  const [ipDemandMatches, setIpDemandMatches] = useState<Record<string, IPDemandMatch[]>>({});
  const [portfolioSummary, setPortfolioSummary] = useState<{ asset_count: number; average_risk_score: number | null; average_commercial_readiness_score: number | null; risk_bands: Record<string, number> } | null>(null);
  const [directoryQuery, setDirectoryQuery] = useState("");
  const [directoryCountry, setDirectoryCountry] = useState("GB");
  const [institutions, setInstitutions] = useState<Institution[]>([]);
  const [marketplaceListings, setMarketplaceListings] = useState<MarketplaceListing[]>([]);
  const [marketplaceBusy, setMarketplaceBusy] = useState(false);
  const [directoryBusy, setDirectoryBusy] = useState(false);
  const [discoveryResults, setDiscoveryResults] = useState<Record<string, DiscoveryResult>>({});
  const [discoveringCase, setDiscoveringCase] = useState("");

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

  async function loadIPAssets() {
    if (!orgId) return;
    try { const result = await api<{ ip_assets: IPAsset[] }>(`/api/developer/technology-intelligence/organisations/${orgId}/ip-assets?limit=100`); setIpAssets((result.ip_assets || []).filter(asset => ["patent_application","granted_patent"].includes(asset.asset_type))); }
    catch (error) { setMessage(error instanceof Error ? error.message : "Patent assets could not be loaded."); }
  }

  async function refreshPortfolio(asset: IPAsset) {
    if (!orgId) return; setPortfolioBusy(asset.ip_asset_id);
    try { const result = await api<PatentSnapshot>(`/api/developer/patent-intelligence/organisations/${orgId}/ip-assets/${asset.ip_asset_id}/portfolio-intelligence/refresh`, { method: "POST", body: JSON.stringify({}) }); setPortfolioResults(current => ({ ...current, [asset.ip_asset_id]: result })); setMessage(`Patent intelligence snapshot saved for ${asset.title}.`); }
    catch (error) { setMessage(error instanceof Error ? error.message : "Patent portfolio refresh failed."); } finally { setPortfolioBusy(""); }
  }

  async function assessAsset(asset: IPAsset) {
    if (!orgId) return; setPortfolioBusy(asset.ip_asset_id);
    try { const result = await api<PortfolioAssessment>(`/api/developer/patent-intelligence/organisations/${orgId}/ip-assets/${asset.ip_asset_id}/portfolio-assessment`, { method: "POST" }); setAssessments(current => ({ ...current, [asset.ip_asset_id]: result })); await loadAssessments(); setMessage(`Risk and commercial readiness assessment saved for ${asset.title}.`); }
    catch (error) { setMessage(error instanceof Error ? error.message : "Portfolio assessment failed."); } finally { setPortfolioBusy(""); }
  }

  async function matchIpAssetToDemand(asset: IPAsset) {
    if (!orgId) return;
    setPortfolioBusy(asset.ip_asset_id);
    try {
      const result = await api<{ matches: IPDemandMatch[] }>(`/api/developer/technology-intelligence/organisations/${orgId}/ip-demand-matches?ip_asset_id=${asset.ip_asset_id}`);
      setIpDemandMatches(current => ({ ...current, [asset.ip_asset_id]: result.matches || [] }));
      setMessage(`Found ${(result.matches || []).length} corporate-demand candidate(s) for ${asset.title}. Verify rights and buyer mandate independently.`);
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "IP-to-demand matching failed.");
    } finally {
      setPortfolioBusy("");
    }
  }

  async function loadAssessments() {
    if (!orgId) return;
    try { const result = await api<{ assessments: Array<{ ip_asset_id: string; risk_score: number; risk_band: string; commercial_readiness_score: number; commercial_readiness_band: string }>; portfolio_summary: NonNullable<typeof portfolioSummary> }>(`/api/developer/patent-intelligence/organisations/${orgId}/portfolio-assessments`); setPortfolioSummary(result.portfolio_summary); }
    catch (error) { setMessage(error instanceof Error ? error.message : "Portfolio assessments could not be loaded."); }
  }

  async function loadMonitor() {
    if (!orgId) return;
    try { const [watches, events] = await Promise.all([api<{ watches: MonitorWatch[] }>(`/api/developer/patent-intelligence/organisations/${orgId}/monitor-watches`), api<{ events: MonitorEvent[] }>(`/api/developer/patent-intelligence/organisations/${orgId}/monitor-events?unacknowledged_only=true`)]); setMonitorWatches(watches.watches || []); setMonitorEvents(events.events || []); } catch (error) { setMessage(error instanceof Error ? error.message : "Patent monitoring data could not be loaded."); }
  }

  async function createWatch(asset: IPAsset, provider: "uspto_odp" | "epo_ops") {
    if (!orgId) return; setPortfolioBusy(asset.ip_asset_id);
    try { await api(`/api/developer/patent-intelligence/organisations/${orgId}/monitor-watches?ip_asset_id=${asset.ip_asset_id}`, { method: "POST", body: JSON.stringify({ provider, cadence_hours: 168 }) }); await loadMonitor(); setMessage(`${provider} monitoring watch configured for ${asset.title}.`); } catch (error) { setMessage(error instanceof Error ? error.message : "Monitoring watch could not be created."); } finally { setPortfolioBusy(""); }
  }

  async function checkWatch(watch: MonitorWatch) {
    if (!orgId) return; setPortfolioBusy(watch.watch_id);
    try { const result = await api<{ event_count: number }>(`/api/developer/patent-intelligence/organisations/${orgId}/monitor-watches/${watch.watch_id}/check`, { method: "POST" }); await loadMonitor(); setMessage(`Monitoring check completed. ${result.event_count} change event(s) detected.`); } catch (error) { setMessage(error instanceof Error ? error.message : "Monitoring check failed."); } finally { setPortfolioBusy(""); }
  }

  async function acknowledgeEvent(event: MonitorEvent) {
    if (!orgId) return; try { await api(`/api/developer/patent-intelligence/organisations/${orgId}/monitor-events/${event.event_id}/acknowledge`, { method: "PATCH" }); await loadMonitor(); } catch (error) { setMessage(error instanceof Error ? error.message : "Event acknowledgement failed."); }
  }

  async function refreshEpo(asset: IPAsset) {
    if (!orgId) return; setPortfolioBusy(asset.ip_asset_id);
    try { const result = await api<PatentSnapshot>(`/api/developer/patent-intelligence/organisations/${orgId}/ip-assets/${asset.ip_asset_id}/epo-ops/refresh`, { method: "POST" }); setPortfolioResults(current => ({ ...current, [asset.ip_asset_id]: result })); setMessage(`EPO OPS family and legal-event snapshot saved for ${asset.title}.`); }
    catch (error) { setMessage(error instanceof Error ? error.message : "EPO OPS refresh failed."); } finally { setPortfolioBusy(""); }
  }

  async function loadMarketplace() {
    if (!orgId) return; setMarketplaceBusy(true);
    try { const result = await api<{ listings: MarketplaceListing[] }>(`/api/developer/technology-intelligence/organisations/${orgId}/licensing-marketplace?limit=50`); setMarketplaceListings(result.listings || []); setMessage(`Loaded ${result.listings.length} published licensing listings.`); }
    catch (error) { setMessage(error instanceof Error ? error.message : "Marketplace could not be loaded."); } finally { setMarketplaceBusy(false); }
  }

  async function searchDirectory(event: React.FormEvent) {
    event.preventDefault(); if (!orgId || directoryQuery.trim().length < 2) return;
    setDirectoryBusy(true);
    try { const result = await api<{ institutions: Institution[] }>(`/api/developer/technology-intelligence/organisations/${orgId}/global-institution-directory/search`, { method: "POST", body: JSON.stringify({ query: directoryQuery, country_code: directoryCountry || null, limit: 20 }) }); setInstitutions(result.institutions || []); setMessage(`Found ${result.institutions.length} institution records from ROR. TTO authority is not implied.`); }
    catch (error) { setMessage(error instanceof Error ? error.message : "Directory search failed."); } finally { setDirectoryBusy(false); }
  }

  async function discoverResearch(caseId: string) {
    if (!orgId) return;
    setDiscoveringCase(caseId);
    try {
      const result = await api<DiscoveryResult>(`/api/developer/technology-intelligence/organisations/${orgId}/commercialisation-cases/${caseId}/research-discovery`, { method: "POST", body: JSON.stringify({ include_ukri: true, limit_per_source: 10 }) });
      setDiscoveryResults(current => ({ ...current, [caseId]: result }));
      setMessage(`Public-source discovery returned ${result.counts.publications} publications, ${result.counts.research_institutions} institutions, ${result.counts.ukri_research_records} UKRI records and ${result.counts.patent_applications} patent records.`);
    } catch (error) { setMessage(error instanceof Error ? error.message : "Research discovery failed."); }
    finally { setDiscoveringCase(""); }
  }

  async function findMatches(caseId: string) {
    if (!orgId) return;
    setMatchingCase(caseId);
    try {
      const result = await api<{ matches: MatchItem[] }>(`/api/developer/technology-intelligence/organisations/${orgId}/commercialisation-cases/${caseId}/matches`);
      setMatchResults(current => ({ ...current, [caseId]: result.matches || [] }));
      setMessage(`Screening returned ${(result.matches || []).length} candidate connections. Review evidence before contacting anyone.`);
    } catch (error) { setMessage(error instanceof Error ? error.message : "Matching failed."); }
    finally { setMatchingCase(""); }
  }

  async function create(event: React.FormEvent) {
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
            <div><span className="muted">{item.lifecycle_stage.replaceAll("_"," ")}</span><br /><button type="button" className="secondary-button" disabled={discoveringCase === item.case_id} onClick={() => void discoverResearch(item.case_id)}>{discoveringCase === item.case_id ? "Searching…" : "Discover global research"}</button> <button type="button" className="secondary-button" disabled={matchingCase === item.case_id} onClick={() => void findMatches(item.case_id)}>{matchingCase === item.case_id ? "Matching…" : "Find partner matches"}</button></div>
            {discoveryResults[item.case_id] && <div className="secret-reveal"><strong>Public research discovery</strong><p>Publications: {discoveryResults[item.case_id].counts.publications} · Institutions: {discoveryResults[item.case_id].counts.research_institutions} · UKRI records: {discoveryResults[item.case_id].counts.ukri_research_records} · Patent records: {discoveryResults[item.case_id].counts.patent_applications}</p>{discoveryResults[item.case_id].publications.slice(0,5).map((publication,index) => <small key={publication.doi || publication.url || index}>{publication.title || publication.doi || publication.url || "Research publication"}</small>)}{discoveryResults[item.case_id].limitations?.map(limit => <small key={limit.provider}>{limit.provider}: {limit.code}</small>)}</div>}
            {matchResults[item.case_id] && <div className="developer-list">
              {matchResults[item.case_id].length ? matchResults[item.case_id].map(match => <div className="developer-list-row" key={match.candidate_id}><div><strong>{match.candidate_name}</strong><small>{match.category.replaceAll("_"," ")} · Evidence: {match.evidence_status}</small><small>Score {match.score}/100 · Keywords: {match.signals.shared_technology_keywords.join(", ") || "none"} · Sector: {match.signals.sector_match ? "match" : "no"} · Geography: {match.signals.geography_match ? "match" : "no"}</small></div></div>) : <p className="muted">No matching candidate profiles in this organisation workspace.</p>}
            </div>}
          </div>
        ))}</div> : <p className="muted">No cases match this view. Register a research discovery or clear the stage filter.</p>}
      </section>
      <section className="developer-panel">
        <div className="section-heading"><div><h2>Global research institution directory</h2><p>Search public research organisation identities and official websites.</p></div></div>
        <form className="developer-form" onSubmit={searchDirectory}>
          <label>Institution, city or research topic<input value={directoryQuery} onChange={event => setDirectoryQuery(event.target.value)} placeholder="e.g. University of Sheffield" minLength={2} /></label>
          <label>Country code<input value={directoryCountry} onChange={event => setDirectoryCountry(event.target.value.toUpperCase().slice(0,2))} maxLength={2} /></label>
          <button type="submit" disabled={directoryBusy || directoryQuery.trim().length < 2}>{directoryBusy ? "Searching…" : "Search global directory"}</button>
        </form>
        <button type="button" className="secondary-button" disabled={marketplaceBusy} onClick={() => void loadMarketplace()}>{marketplaceBusy ? "Loading…" : "Browse licensing marketplace"}</button>
        {marketplaceListings.length > 0 && <div className="developer-list">{marketplaceListings.map(item => <div className="developer-list-row" key={item.listing_id}><div><strong>{item.title}</strong><small>{item.institution_name} · {item.country_code || "Country not supplied"} · {item.licensing_model.replaceAll("_"," ")}</small><small>{item.availability_status.replaceAll("_"," ")} · Field: {item.field_of_use || "Not specified"} · Territories: {item.target_territories.join(", ") || "Not specified"}</small><small>{item.summary}</small></div></div>)}</div>}
        {institutions.length > 0 && <div className="developer-list">{institutions.map(item => <div className="developer-list-row" key={item.ror_id}><div><strong>{item.institution_name}</strong><small>{item.city || "Location not supplied"}{item.country_code ? ` · ${item.country_code}` : ""} · {item.institution_types.join(", ")}</small><small>ROR: {item.ror_id}</small>{item.website_url && <a href={item.website_url} target="_blank" rel="noreferrer">Institution website</a>}</div></div>)}</div>}
      </section>
      <section className="developer-panel">
        <div className="section-heading"><div><h2>Patent portfolio intelligence</h2><p>Refresh source-backed patent family, assignment and technology classification snapshots.</p></div><button type="button" className="secondary-button" onClick={() => void loadIPAssets()}>Load patent assets</button></div>
        {ipAssets.length > 0 ? <div className="developer-list">{ipAssets.map(asset => <div className="developer-list-row" key={asset.ip_asset_id}><div><strong>{asset.title}</strong><small>{asset.application_number || "No application number"} · {asset.jurisdiction || "Jurisdiction not recorded"} · Legal status: {asset.legal_status} · Ownership: {asset.ownership_status}</small><button type="button" className="secondary-button" disabled={!asset.application_number || portfolioBusy === asset.ip_asset_id} onClick={() => void refreshPortfolio(asset)}>{portfolioBusy === asset.ip_asset_id ? "Refreshing…" : "Refresh USPTO intelligence"}</button><button type="button" className="secondary-button" disabled={!asset.publication_number || portfolioBusy === asset.ip_asset_id} onClick={() => void refreshEpo(asset)}>{portfolioBusy === asset.ip_asset_id ? "Refreshing…" : "Refresh EPO OPS family & legal events"}</button><button type="button" className="secondary-button" disabled={portfolioBusy === asset.ip_asset_id} onClick={() => void assessAsset(asset)}>{portfolioBusy === asset.ip_asset_id ? "Assessing…" : "Assess portfolio risk & readiness"}</button><button type="button" className="secondary-button" disabled={portfolioBusy === asset.ip_asset_id} onClick={() => void matchIpAssetToDemand(asset)}>{portfolioBusy === asset.ip_asset_id ? "Matching…" : "Find corporate demand matches"}</button>{assessments[asset.ip_asset_id] && <small>Risk: {assessments[asset.ip_asset_id].risk_score}/100 ({assessments[asset.ip_asset_id].risk_band}) · Commercial readiness: {assessments[asset.ip_asset_id].commercial_readiness_score}/100 ({assessments[asset.ip_asset_id].commercial_readiness_band})</small>}{ipDemandMatches[asset.ip_asset_id] && <div className="secret-reveal"><strong>Corporate demand candidates</strong>{ipDemandMatches[asset.ip_asset_id].length ? ipDemandMatches[asset.ip_asset_id].map(match => <small key={match.demand_profile.id}>{match.demand_profile.organisation_name} · {match.demand_profile.demand_type.replaceAll("_"," ")} · Match score {match.candidate_score}/100 · {match.score_basis.map(signal => signal.factor.replaceAll("_"," ")).join(", ")} · Evidence: {match.demand_profile.evidence_status}</small>) : <small>No matching corporate demand profiles in this organisation workspace.</small>}</div>}<button type="button" className="secondary-button" disabled={!asset.application_number || portfolioBusy === asset.ip_asset_id} onClick={() => void createWatch(asset,"uspto_odp")}>Watch USPTO changes</button><button type="button" className="secondary-button" disabled={!asset.publication_number || portfolioBusy === asset.ip_asset_id} onClick={() => void createWatch(asset,"epo_ops")}>Watch EPO changes</button>{portfolioResults[asset.ip_asset_id] && <small>{portfolioResults[asset.ip_asset_id].portfolio_signals ? `USPTO assignments: ${portfolioResults[asset.ip_asset_id].portfolio_signals!.assignment_record_count} · Parent links: ${portfolioResults[asset.ip_asset_id].portfolio_signals!.parent_continuity_count} · Child links: ${portfolioResults[asset.ip_asset_id].portfolio_signals!.child_continuity_count} · Foreign priorities: ${portfolioResults[asset.ip_asset_id].portfolio_signals!.foreign_priority_count} · Classifications: ${portfolioResults[asset.ip_asset_id].portfolio_signals!.classification_count}` : `EPO OPS family members: ${portfolioResults[asset.ip_asset_id].signals?.family_member_count ?? 0} · Legal events: ${portfolioResults[asset.ip_asset_id].signals?.legal_event_count ?? 0}`}</small>}</div></div>)}</div> : <p className="muted">Load patent assets from your organisation's IP register. Use recorded application numbers for USPTO and publication numbers for EPO OPS.</p>}
      </section>
      <section className="developer-panel">
        <div className="section-heading"><div><h2>Portfolio risk & commercial readiness</h2><p>Evidence-weighted screening indicators across saved asset assessments.</p></div><button type="button" className="secondary-button" onClick={() => void loadAssessments()}>Load portfolio scores</button></div>
        {portfolioSummary && <div className="developer-list"><div className="developer-list-row"><div><strong>{portfolioSummary.asset_count} assessed assets</strong><small>Average risk: {portfolioSummary.average_risk_score ?? "—"}/100 · Average commercial readiness: {portfolioSummary.average_commercial_readiness_score ?? "—"}/100</small><small>Risk bands: {Object.entries(portfolioSummary.risk_bands).map(([band,count]) => `${band}: ${count}`).join(" · ")}</small></div></div></div>}
        <p className="note">Scores are screening indicators based on recorded legal/ownership fields, evidence snapshots, expiry dates and monitoring events. They are not legal opinions, patent valuations, investment recommendations or proof of market demand.</p>
      </section>
      <section className="developer-panel">
        <div className="section-heading"><div><h2>Patent monitoring & change alerts</h2><p>Review source-record changes detected during authorised monitoring checks.</p></div><button type="button" className="secondary-button" onClick={() => void loadMonitor()}>Load monitoring</button></div>
        {monitorWatches.map(watch => <div className="developer-list-row" key={watch.watch_id}><div><strong>{watch.provider} · every {watch.cadence_hours} hours</strong><small>Status: {watch.status} · Next due: {new Date(watch.next_check_at).toLocaleString()}</small><button type="button" className="secondary-button" disabled={portfolioBusy === watch.watch_id} onClick={() => void checkWatch(watch)}>{portfolioBusy === watch.watch_id ? "Checking…" : "Run check now"}</button></div></div>)}
        {monitorEvents.map(event => <div className="developer-list-row" key={event.event_id}><div><strong>{event.severity.toUpperCase()} · {event.event_type}</strong><small>{event.summary} · {event.provider} · {new Date(event.detected_at).toLocaleString()}</small><button type="button" className="secondary-button" onClick={() => void acknowledgeEvent(event)}>Acknowledge</button></div></div>)}
        {!monitorWatches.length && !monitorEvents.length && <p className="muted">Load monitoring to view configured watches and unacknowledged events.</p>}
      </section>
      <p className="note">Candidate records are not verified licensing offers. Publication affiliations and patent register entries do not establish current ownership or authority to license. Evidence review, participant consent and institutional confirmation must be recorded before disclosure or transaction steps.</p>
    </div>
  );
}
