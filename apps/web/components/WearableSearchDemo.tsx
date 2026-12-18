"use client";

import { FormEvent, useEffect, useRef, useState } from "react";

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
type SpeechAlternative = { transcript: string };
type SpeechResult = { 0: SpeechAlternative; isFinal: boolean };
type SpeechEvent = { resultIndex: number; results: ArrayLike<SpeechResult> };
type SpeechErrorEvent = { error: string };
type SpeechRecognitionLike = {
  lang: string;
  interimResults: boolean;
  maxAlternatives: number;
  onresult: ((event: SpeechEvent) => void) | null;
  onerror: ((event: SpeechErrorEvent) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
};
type SpeechWindow = Window & {
  SpeechRecognition?: new () => SpeechRecognitionLike;
  webkitSpeechRecognition?: new () => SpeechRecognitionLike;
};

export default function WearableSearchDemo() {
  const [query, setQuery] = useState("");
  const [data, setData] = useState<SearchResponse | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [listening, setListening] = useState(false);
  const [voiceMessage, setVoiceMessage] = useState("");
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);

  useEffect(() => () => {
    recognitionRef.current?.stop();
    if (typeof window !== "undefined" && "speechSynthesis" in window) window.speechSynthesis.cancel();
  }, []);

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

  function startVoiceInput() {
    const speechWindow = window as SpeechWindow;
    const Recognition = speechWindow.SpeechRecognition || speechWindow.webkitSpeechRecognition;
    if (!Recognition) {
      setVoiceMessage("Voice input is not supported by this browser. You can still type your search.");
      return;
    }
    if (listening) {
      recognitionRef.current?.stop();
      setListening(false);
      return;
    }
    const recognition = new Recognition();
    recognition.lang = navigator.language || "en-GB";
    recognition.interimResults = true;
    recognition.maxAlternatives = 1;
    recognition.onresult = (event) => {
      const latest = event.results[event.results.length - 1];
      if (latest?.[0]?.transcript) setQuery(latest[0].transcript);
    };
    recognition.onerror = (event) => {
      setVoiceMessage(event.error === "not-allowed"
        ? "Microphone permission was denied. Allow it in your browser settings or type your search."
        : `Voice input stopped: ${event.error}. You can type your search instead.`);
      setListening(false);
    };
    recognition.onend = () => setListening(false);
    recognitionRef.current = recognition;
    setVoiceMessage("Listening. Speak your search, then select Search ORIOM7.");
    try {
      recognition.start();
      setListening(true);
    } catch {
      setVoiceMessage("The microphone could not be started. Please type your search.");
      setListening(false);
    }
  }

  function speakResults() {
    if (!data || data.results.length === 0 || !("speechSynthesis" in window)) {
      setVoiceMessage("Spoken results are unavailable on this device.");
      return;
    }
    window.speechSynthesis.cancel();
    const summary = data.results.map((item, index) =>
      `Result ${index + 1}. ${item.title}. ${item.snippet}`
    ).join(". ");
    const utterance = new SpeechSynthesisUtterance(summary);
    utterance.lang = navigator.language || "en-GB";
    window.speechSynthesis.speak(utterance);
    setVoiceMessage("Reading the returned result titles and summaries aloud.");
  }

  function stopSpeaking() {
    if ("speechSynthesis" in window) window.speechSynthesis.cancel();
    setVoiceMessage("Spoken results stopped.");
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
          <button className="secondary-button" type="button" onClick={startVoiceInput} aria-pressed={listening}>{listening ? "Stop listening" : "Use voice input"}</button>
          <button className="primary-button" type="submit" disabled={busy || !query.trim()}>{busy ? "Searching…" : "Search ORIOM7"}</button>
        </div>
      </form>
      <p className="status" role="status" aria-live="polite" data-kind={error ? "error" : "idle"}>{error || (busy ? "Searching the ORIOM7 index…" : voiceMessage)}</p>
      {data && (
        <div className="agent-result" aria-live="polite">
          <div className="workspace-section-heading">
            <h3>{data.result_count} {data.result_count === 1 ? "result" : "results"}</h3>
            <div className="review-actions">
              <button className="secondary-button" type="button" onClick={speakResults} disabled={data.result_count === 0}>Read results aloud</button>
              <button className="secondary-button" type="button" onClick={stopSpeaking}>Stop audio</button>
            </div>
          </div>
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
      <p className="note">Voice capture starts only when you select the microphone control. Browser support and microphone permission vary by device. Audio is processed by the browser speech-recognition service; this prototype does not provide an on-device or end-to-end encrypted voice pipeline.</p>
    </section>
  );
}
