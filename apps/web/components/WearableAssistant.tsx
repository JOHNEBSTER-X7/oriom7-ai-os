"use client";

import { FormEvent, useState } from "react";

type AssistantResponse = {
  output_text: string;
  grounding: "not_requested";
  memory_used: false;
  tools_enabled: false;
  actions_enabled: false;
  notice: string;
};

export default function WearableAssistant() {
  const [prompt, setPrompt] = useState("");
  const [answer, setAnswer] = useState<AssistantResponse | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function ask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const clean = prompt.trim();
    if (!clean || busy) return;
    setBusy(true);
    setError("");
    setAnswer(null);
    try {
      const response = await fetch("/api/wearable/assistant", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({ prompt: clean, max_output_tokens: 350 }),
        cache: "no-store",
      });
      const payload = await response.json();
      if (!response.ok) {
        const detail = typeof payload.detail === "object" ? payload.detail?.message : payload.detail;
        throw new Error(detail || payload.error || "ORIOM7 could not answer this request.");
      }
      setAnswer(payload as AssistantResponse);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "ORIOM7 could not answer this request.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="research-search-card" aria-labelledby="wearable-assistant-title">
      <p className="eyebrow">GENERAL AI · NO CONNECTED RECORDS</p>
      <h2 id="wearable-assistant-title">Ask ORIOM7</h2>
      <p>Ask a general question and receive a concise answer designed for a small screen. This assistant cannot access your account, private records, live rates or transactions.</p>
      <form className="research-form" onSubmit={ask}>
        <label htmlFor="wearable-assistant-prompt">Your question</label>
        <textarea id="wearable-assistant-prompt" rows={2} maxLength={1200} required value={prompt} onChange={event => setPrompt(event.target.value)} placeholder="For example: Explain how a letter of credit works…" />
        <div className="research-form-footer">
          <span className="muted">{prompt.length}/1200 characters</span>
          <button className="primary-button" type="submit" disabled={busy || !prompt.trim()}>{busy ? "Thinking…" : "Ask ORIOM7"}</button>
        </div>
      </form>
      <p className="status" role="status" aria-live="polite" data-kind={error ? "error" : "idle"}>{error || (busy ? "Preparing a concise response…" : "")}</p>
      {answer && (
        <div className="agent-result" aria-live="polite">
          <h3>ORIOM7 response</h3>
          <p className="research-answer">{answer.output_text}</p>
          <p className="note">{answer.notice}</p>
          <p><strong>Memory:</strong> No. <strong>Tools:</strong> Disabled. <strong>Transactions:</strong> Disabled.</p>
        </div>
      )}
    </section>
  );
}
