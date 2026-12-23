"use client";

import { useState } from "react";

const examples = [
  { label: "Search approved prompt catalogue", method: "GET", path: "/v1/prompt-catalogue/search?q=research&limit=5",
    description: "Returns approved prompt metadata. Prompt content is not included in search results." },
  { label: "List developer plans", method: "GET", path: "/v1/enterprise/plans",
    description: "Returns the current plan catalogue. Plan values are illustrative until billing enforcement is connected." },
];
export default function ApiExplorer() {
  const [apiKey, setApiKey] = useState("");
  const [selected, setSelected] = useState("0");
  const [result, setResult] = useState("");
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);
  const example = examples[Number(selected)] || examples[0];

  async function send() {
    if (!apiKey.trim()) { setStatus("Enter an API key. It is used for this request only and is not saved."); return; }
    setBusy(true); setStatus("Sending request…"); setResult("");
    try {
      const path = example.path.startsWith("/v1/enterprise/")
        ? "/api/developer/enterprise/" + example.path.slice("/v1/enterprise/".length)
        : "/api/developer/catalogue/" + example.path.slice("/v1/prompt-catalogue/".length);
      const response = await fetch(path, { method: example.method, credentials: "same-origin", cache: "no-store",
        headers: { Accept: "application/json", Authorization: "Bearer " + apiKey } });
      const raw = await response.text();
      let formatted = raw;
      try { formatted = JSON.stringify(JSON.parse(raw), null, 2); } catch {}
      setResult(formatted); setStatus(`HTTP ${response.status} · ${response.ok ? "Success" : "Request failed"}`);
    } catch (error) { setStatus(error instanceof Error ? error.message : "Request failed."); }
    finally { setBusy(false); }
  }

  return <section className="developer-panel" aria-labelledby="api-explorer-title">
    <div className="developer-panel-heading"><div><p className="eyebrow">API PLAYGROUND</p><h2 id="api-explorer-title">Interactive API explorer</h2></div></div>
    <p className="note">Try a read-only endpoint using an existing ORIOM7 API key. The key stays in this page's memory and is not stored. Requests are sent through the same-origin server proxy.</p>
    <div className="developer-explorer-form">
      <label htmlFor="explorer-key">API key</label>
      <input id="explorer-key" type="password" autoComplete="off" value={apiKey} onChange={e => setApiKey(e.target.value)} placeholder="oriom7_…" />
      <label htmlFor="explorer-endpoint">Endpoint</label>
      <select id="explorer-endpoint" value={selected} onChange={e => { setSelected(e.target.value); setResult(""); }}>
        {examples.map((item,index) => <option value={index} key={item.path}>{item.label}</option>)}
      </select>
      <div className="explorer-request"><span>{example.method}</span><code>{example.path}</code></div>
      <p className="muted">{example.description}</p>
      <button className="primary-button" type="button" onClick={() => void send()} disabled={busy || !apiKey.trim()}>{busy ? "Sending…" : "Send request"}</button>
    </div>
    <p className="status" role="status" aria-live="polite">{status}</p>
    {result && <pre className="explorer-response" aria-label="API response">{result}</pre>}
  </section>;
}
