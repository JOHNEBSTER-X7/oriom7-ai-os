"use client";

import { FormEvent, useState } from "react";

type WearableResult = {
  id: string;
  title: string;
  snippet: string;
  source: { type: string; provider: string; url: string | null };
  retrieved_at: string;
  published_at: string | null;
  language: string | null;
};
type SearchResponse = {
  result_count: number;
  results: WearableResult[];
  actions_enabled: false;
  notice: string;
};

export default function WearableSearchDemo() {
  const [query, setQuery] = useState("");
  const [data, setData] = useState<SearchResponse | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const clean = query.trim();
    if (!clean || busy) return;
    setBusy(true);
    setError("");
    setData(null);
    try {
      const response = await fetch("/api/wearable/search", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({ query: clean, limit: 5, sources: ["oriom7_index"] }),
        cache: "no-store",
      });
      const payload = await response.json();
      if (!response.ok) {
        const detail = typeof payload.detail === "object" ? payload.detail?.message : payload.detail;
        throw new Error(detail || payload.error || (response.status === 401
          ? "Sign-in is required before wearable search can be used."
          : "Search could not be completed."));
      }
      setData(payload as SearchResponse);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Search could not be completed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="research-search-card" aria-labelledby="wearable-search-title">
      <div className="workspace-section-heading">
        <h2 id="wearable-search-title">ORIOM7 wearable search</h2>
        <span className="count-pill">≤5</span>
      </div>
      <p>Test the compact search experience intended for a DRAGO X smartwatch companion. Results are retrieved from the owned ORIOM7 index only.</p>
      <form className="research-form" onSubmit={submit}>
        <label htmlFor="wearable-query">What would you like to find?</label>
        <textarea id="wearable-query" value={query} onChange={(event) => setQuery(event.target.value)} maxLength={500} required placeholder="Search a saved guide, supplier document or knowledge record…" />
        <div className="research-form-footer">
          <span className="muted">{query.trim().length}/500 characters</span>
          <button className="primary-button" type="submit" disabled={busy || !query.trim()}>{busy ? "Searching…" : "Search ORIOM7"}</button>
        </div>
      </form>
      <p className="status" role="status" aria-live="polite" data-kind={error ? "error" : "idle"}>{error || (busy ? "Searching the ORIOM7 index…" : "")}</p>
      {data && (
        <div className="agent-result" aria-live="polite">
          <h3>{data.result_count} {data.result_count === 1 ? "result" : "results"}</h3>
          {data.results.length > 0 ? (
            <div className="source-cards">
              {data.results.map((item) => (
                <article className="source-card" key={item.id}>
                  <div className="source-card-meta"><span>{item.source.provider}</span><span>{item.language || "Language not supplied"}</span></div>
                  <h3>{item.source.url ? <a href={item.source.url} target="_blank" rel="noreferrer">{item.title}</a> : item.title}</h3>
                  <p>{item.snippet || "No preview text supplied."}</p>
                  <small>Retrieved {new Date(item.retrieved_at).toLocaleString()}</small>
                </article>
              ))}
            </div>
          ) : <p>No matching records were returned from the owned ORIOM7 index.</p>}
          <p className="research-disclaimer">{data.notice}</p>
          <p><strong>Actions enabled:</strong> No. This prototype is search and information retrieval only.</p>
        </div>
      )}
    </section>
  );
}
