"use client";

import { useEffect, useState } from "react";

type Entry = {
  slug: string; entity_type: string; name: string; developer: string | null;
  region: string; country: string | null; description: string; official_url: string | null;
  github_url: string | null; api_docs_url: string | null; research_url: string | null;
  partnership_url: string | null; categories: string[]; modalities: string[];
  weights_access: string; licence_name: string | null; commercial_use_status: string;
  availability: string; evidence_status: string; last_verified_at: string | null;
};
type Stats = { total: number; target: number; target_reached: boolean; breakdown: Array<{region:string;entity_type:string;count:number}> };

export default function GlobalAIRegistry() {
  const [items, setItems] = useState<Entry[]>([]);
  const [stats, setStats] = useState<Stats | null>(null);
  const [query, setQuery] = useState("");
  const [region, setRegion] = useState("");
  const [kind, setKind] = useState("");
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");

  async function load() {
    setBusy(true); setError("");
    const params = new URLSearchParams({ limit: "50" });
    if (query.trim()) params.set("q", query.trim());
    if (region) params.set("region", region);
    if (kind) params.set("entity_type", kind);
    try {
      const [catalogue, summary] = await Promise.all([
        fetch("/api/global-ai/entities?" + params.toString(), { cache: "no-store" }),
        fetch("/api/global-ai/stats", { cache: "no-store" }),
      ]);
      const data = await catalogue.json();
      const totals = await summary.json();
      if (!catalogue.ok) throw new Error(data.detail?.message || data.error || "Catalogue request failed.");
      if (!summary.ok) throw new Error(totals.detail?.message || totals.error || "Registry statistics are unavailable.");
      setItems(data.items || []); setStats(totals);
    } catch (e) {
      setError(e instanceof Error ? e.message : "ORIOM7 could not load the AI registry.");
    } finally { setBusy(false); }
  }

  useEffect(() => { void load(); }, [region, kind]);

  function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault(); void load();
  }

  return (
    <div className="research-workspace">
      <section className="research-intro">
        <p className="eyebrow">ORIOM7 · GLOBAL TECHNOLOGY INTELLIGENCE</p>
        <h1>Global AI Intelligence Registry</h1>
        <p>Discover foundation models, autonomous agents, frameworks, AI companies, research organisations and infrastructure across five major AI regions.</p>
      </section>

      <section className="research-search-card" aria-label="Registry search and filters">
        <form className="research-form" onSubmit={submit}>
          <label htmlFor="global-ai-query">Search models, agents, developers and technologies</label>
          <input id="global-ai-query" value={query} onChange={e => setQuery(e.target.value)}
            placeholder="Try DeepSeek, Qwen, agent frameworks, robotics…" maxLength={160} />
          <div className="research-form-footer">
            <label>Region
              <select value={region} onChange={e => setRegion(e.target.value)}>
                <option value="">All regions</option>
                {["China","United States","Europe","South Korea","Japan","International","Other"].map(x => <option key={x}>{x}</option>)}
              </select>
            </label>
            <label>Type
              <select value={kind} onChange={e => setKind(e.target.value)}>
                <option value="">All types</option>
                {["model","agent","framework","provider","research_organisation","platform","infrastructure","dataset","benchmark"].map(x => <option key={x} value={x}>{x.replaceAll("_"," ")}</option>)}
              </select>
            </label>
            <button className="primary-button" type="submit" disabled={busy}>Search registry</button>
          </div>
        </form>
      </section>

      {stats && <section className="research-answer-card" aria-label="Registry coverage">
        <div className="workspace-section-heading">
          <div><p className="eyebrow">CATALOGUE COVERAGE</p><h2>{stats.total.toLocaleString()} published records</h2></div>
          <strong>{Math.min(100, Math.round(stats.total / stats.target * 100))}% of 500-record target</strong>
        </div>
        <div className="status" role="status">The catalogue is being expanded in verified batches. The target is not represented as the current record count.</div>
      </section>}

      {error && <p className="status" role="alert">{error}</p>}
      {busy ? <p className="status" role="status">Loading the global AI catalogue…</p> :
        <section className="research-answer-card" aria-labelledby="global-ai-results">
          <div className="workspace-section-heading"><div><p className="eyebrow">DIRECTORY</p><h2 id="global-ai-results">AI models, agents and platforms</h2></div><span className="muted">{items.length} shown</span></div>
          {items.length === 0 ? <p>No matching records. Try another search or region.</p> :
            <div className="registry-grid">
              {items.map(item => <article className="registry-card" key={item.slug}>
                <div className="registry-card-meta"><span>{item.region}{item.country ? " · " + item.country : ""}</span><span>{item.entity_type.replaceAll("_"," ")}</span></div>
                <h3>{item.name}</h3>
                <p className="muted">{item.developer || "Developer not recorded"}</p>
                <p>{item.description}</p>
                <div className="registry-tags">{item.categories.map(tag => <span key={tag}>{tag}</span>)}</div>
                <dl className="registry-details">
                  <div><dt>Weights</dt><dd>{item.weights_access.replaceAll("_"," ")}</dd></div>
                  <div><dt>Commercial use</dt><dd>{item.commercial_use_status.replaceAll("_"," ")}</dd></div>
                  <div><dt>Evidence</dt><dd>{item.evidence_status.replaceAll("_"," ")}</dd></div>
                </dl>
                <nav className="registry-links" aria-label={"Resources for " + item.name}>
                  {item.official_url && <a href={item.official_url} target="_blank" rel="noreferrer">Official site ↗</a>}
                  {item.github_url && <a href={item.github_url} target="_blank" rel="noreferrer">GitHub ↗</a>}
                  {item.api_docs_url && <a href={item.api_docs_url} target="_blank" rel="noreferrer">API docs ↗</a>}
                  {item.research_url && <a href={item.research_url} target="_blank" rel="noreferrer">Research ↗</a>}
                  {item.partnership_url && <a href={item.partnership_url} target="_blank" rel="noreferrer">Partnership contact ↗</a>}
                </nav>
              </article>)}
            </div>}
        </section>}
    </div>
  );
}
