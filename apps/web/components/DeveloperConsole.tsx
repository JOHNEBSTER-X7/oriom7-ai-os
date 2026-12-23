"use client";

import ApiExplorer from "./ApiExplorer";
import OAuthClientManager from "./OAuthClientManager";
import { useCallback, useEffect, useState } from "react";

type Org = { org_id: string; name: string; slug: string; role: string };
type Overview = { organisation: { name: string; slug: string; plan_id: string; subscription_status: string };
  current_month_usage: { requests: number; input_tokens: number; output_tokens: number };
  active_api_keys: number; enabled_webhooks: number };
type Key = { key_id: string; name: string; key_prefix: string; scopes: string[]; created_at: string; revoked_at?: string | null };
type Hook = { webhook_id: string; name: string; url: string; events: string[]; enabled: boolean };
type Daily = { day: string; requests: number; input_tokens: number; output_tokens: number };

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, { ...init, credentials: "same-origin", cache: "no-store",
    headers: { Accept: "application/json", ...(init?.body ? { "Content-Type": "application/json" } : {}), ...init?.headers } });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = payload?.detail?.code || payload?.detail?.message || payload?.error;
    throw new Error(detail || `Request failed (${response.status})`);
  }
  return payload as T;
}

export default function DeveloperConsole() {
  const [orgs, setOrgs] = useState<Org[]>([]);
  const [orgId, setOrgId] = useState("");
  const [overview, setOverview] = useState<Overview | null>(null);
  const [daily, setDaily] = useState<Daily[]>([]);
  const [keys, setKeys] = useState<Key[]>([]);
  const [hooks, setHooks] = useState<Hook[]>([]);
  const [newSecret, setNewSecret] = useState("");
  const [keyName, setKeyName] = useState("My application");
  const [hookName, setHookName] = useState("Production endpoint");
  const [hookUrl, setHookUrl] = useState("");
  const [hookEvents, setHookEvents] = useState("prompt.published");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("Connect to your ORIOM7 organisation to load developer tools.");

  const load = useCallback(async (id: string) => {
    if (!id) return;
    setBusy(true); setMessage("Loading organisation data…");
    try {
      const [o, u, k, h] = await Promise.all([
        api<Overview>(`/api/developer/organisations/${id}/overview`),
        api<{ series: Daily[] }>(`/api/developer/organisations/${id}/usage/daily?days=30`),
        api<{ api_keys: Key[] }>(`/api/developer/enterprise/organisations/${id}/api-keys`),
        api<{ webhooks: Hook[] }>(`/api/developer/organisations/${id}/webhooks`),
      ]);
      setOverview(o); setDaily(u.series || []); setKeys(k.api_keys || []); setHooks(h.webhooks || []);
      setMessage("Organisation data loaded.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Could not load developer data.");
      setOverview(null); setDaily([]); setKeys([]); setHooks([]);
    } finally { setBusy(false); }
  }, []);

  useEffect(() => {
    api<{ organisations: Org[] }>("/api/developer/enterprise/organisations")
      .then(result => {
        const list = result.organisations || []; setOrgs(list);
        if (list[0]) setOrgId(list[0].org_id);
        else setMessage("No organisation is available. Create one through your ORIOM7 account before using the developer console.");
      })
      .catch(error => setMessage(error instanceof Error ? error.message : "Sign in to load organisations."));
  }, []);

  useEffect(() => { if (orgId) void load(orgId); }, [orgId, load]);

  async function createKey(event: React.FormEvent) {
    event.preventDefault(); if (!orgId) return;
    setBusy(true);
    try {
      const result = await api<{ secret: string; key: Key }>(`/api/developer/enterprise/organisations/${orgId}/api-keys`,
        { method: "POST", body: JSON.stringify({ name: keyName, scopes: ["prompt:read", "evaluation:run", "marketplace:read"] }) });
      setNewSecret(result.secret); setMessage("API key created. Copy the secret now; it will not be shown again.");
      await load(orgId);
    } catch (error) { setMessage(error instanceof Error ? error.message : "Could not create API key."); }
    finally { setBusy(false); }
  }

  async function revokeKey(id: string) {
    if (!orgId || !window.confirm("Revoke this API key? Existing integrations using it will stop working.")) return;
    try { await api(`/api/developer/enterprise/organisations/${orgId}/api-keys/${id}`, { method: "DELETE" }); setMessage("API key revoked."); await load(orgId); }
    catch (error) { setMessage(error instanceof Error ? error.message : "Could not revoke API key."); }
  }

  async function createHook(event: React.FormEvent) {
    event.preventDefault(); if (!orgId) return;
    try {
      const result = await api<{ signing_secret: string }>(`/api/developer/organisations/${orgId}/webhooks`,
        { method: "POST", body: JSON.stringify({ name: hookName, url: hookUrl, events: hookEvents.split(",").map(x => x.trim()).filter(Boolean) }) });
      setNewSecret(result.signing_secret); setMessage("Webhook configuration saved. Signing secret shown once. Delivery is not active yet.");
      setHookUrl(""); await load(orgId);
    } catch (error) { setMessage(error instanceof Error ? error.message : "Could not create webhook."); }
  }

  async function toggleHook(hook: Hook) {
    try { await api(`/api/developer/organisations/${orgId}/webhooks/${hook.webhook_id}`,
      { method: "PATCH", body: JSON.stringify({ enabled: !hook.enabled }) }); await load(orgId); }
    catch (error) { setMessage(error instanceof Error ? error.message : "Could not update webhook."); }
  }

  const maxRequests = Math.max(1, ...daily.map(item => item.requests));
  return (
    <div className="developer-content">
      <section className="developer-intro">
        <p className="eyebrow">ORIOM7 · DEVELOPER PLATFORM</p>
        <h1>Build with ORIOM7.</h1>
        <p>Manage API credentials, monitor usage, inspect subscription status and configure event endpoints.</p>
      </section>

      <section className="developer-toolbar" aria-label="Organisation selection">
        <label htmlFor="developer-org">Organisation</label>
        <select id="developer-org" value={orgId} onChange={e => setOrgId(e.target.value)} disabled={!orgs.length}>
          {orgs.map(org => <option key={org.org_id} value={org.org_id}>{org.name} · {org.role}</option>)}
        </select>
        <button className="secondary-button" type="button" onClick={() => void load(orgId)} disabled={!orgId || busy}>Refresh</button>
      </section>
      <p className="status" role="status" aria-live="polite">{message}</p>

      {overview && <>
        <section className="developer-metrics" aria-label="Organisation metrics">
          <article className="developer-card"><span className="muted">Plan</span><strong>{overview.organisation.plan_id}</strong><small>{overview.organisation.subscription_status}</small></article>
          <article className="developer-card"><span className="muted">Requests this month</span><strong>{overview.current_month_usage.requests.toLocaleString()}</strong><small>Recorded API requests</small></article>
          <article className="developer-card"><span className="muted">Active API keys</span><strong>{overview.active_api_keys}</strong><small>Credentials not revoked</small></article>
          <article className="developer-card"><span className="muted">Enabled endpoints</span><strong>{overview.enabled_webhooks}</strong><small>Delivery worker not active</small></article>
        </section>

        <section className="developer-panel">
          <div className="developer-panel-heading"><div><p className="eyebrow">OBSERVABILITY</p><h2>API usage · last 30 days</h2></div><span className="muted">Requests per day</span></div>
          {daily.length ? <div className="usage-bars" role="img" aria-label="Daily API request volumes for the last 30 days">
            {daily.map(item => <div className="usage-bar-item" key={item.day} title={`${item.day}: ${item.requests} requests`}>
              <div className="usage-bar-track"><span style={{ height: `${Math.max(3, item.requests / maxRequests * 100)}%` }} /></div>
              <small>{item.day.slice(8)}</small>
            </div>)}
          </div> : <p className="muted">No usage events have been recorded for this period.</p>}
        </section>

        <section className="developer-panel">
          <div className="developer-panel-heading"><div><p className="eyebrow">AUTHENTICATION</p><h2>API keys</h2></div></div>
          <form className="developer-inline-form" onSubmit={createKey}>
            <label htmlFor="key-name">Key name</label><input id="key-name" value={keyName} onChange={e => setKeyName(e.target.value)} minLength={2} maxLength={100} required />
            <button className="primary-button" disabled={busy}>Create API key</button>
          </form>
          {newSecret && <div className="secret-reveal"><strong>Copy this secret now</strong><code>{newSecret}</code><button className="secondary-button" onClick={() => navigator.clipboard?.writeText(newSecret)}>Copy secret</button><button className="secondary-button" onClick={() => setNewSecret("")}>Dismiss</button></div>}
          <div className="developer-list">{keys.map(key => <div className="developer-list-row" key={key.key_id}>
            <div><strong>{key.name}</strong><small>{key.key_prefix} · {(key.scopes || []).join(", ")}</small></div>
            {key.revoked_at ? <span className="muted">Revoked</span> : <button className="secondary-button danger-button" onClick={() => void revokeKey(key.key_id)}>Revoke</button>}
          </div>)}{!keys.length && <p className="muted">No API keys found.</p>}</div>
        </section>

        <section className="developer-panel">
          <div className="developer-panel-heading"><div><p className="eyebrow">EVENT INTEGRATIONS</p><h2>Webhook endpoints</h2></div></div>
          <p className="note">Endpoint configuration is available, but event dispatch and retries are not yet active. Do not rely on these endpoints for production event delivery.</p>
          <form className="developer-webhook-form" onSubmit={createHook}>
            <label htmlFor="hook-name">Name</label><input id="hook-name" value={hookName} onChange={e => setHookName(e.target.value)} minLength={2} maxLength={100} required />
            <label htmlFor="hook-url">HTTPS endpoint URL</label><input id="hook-url" type="url" value={hookUrl} onChange={e => setHookUrl(e.target.value)} placeholder="https://example.com/oriom7-events" required />
            <label htmlFor="hook-events">Events (comma-separated)</label><input id="hook-events" value={hookEvents} onChange={e => setHookEvents(e.target.value)} required />
            <button className="primary-button">Save endpoint</button>
          </form>
          <div className="developer-list">{hooks.map(hook => <div className="developer-list-row" key={hook.webhook_id}>
            <div><strong>{hook.name}</strong><small>{hook.url} · {hook.events.join(", ")}</small></div>
            <button className="secondary-button" onClick={() => void toggleHook(hook)}>{hook.enabled ? "Disable" : "Enable"}</button>
          </div>)}{!hooks.length && <p className="muted">No webhook endpoints configured.</p>}</div>
        </section>
      </>}
      {orgId && <OAuthClientManager orgId={orgId} />}
      <ApiExplorer />
    </div>
  );
}
