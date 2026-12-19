"use client";

import { useRef, useState } from "react";
import type { FormEvent } from "react";

type Result = {
  id: string; title: string; url: string; snippet: string; provider: string;
  source_type: string; retrieved_at: string; published_at?: string | null;
};
type Citation = { id: string; title: string; url: string };
type SearchPayload = {
  results?: Result[]; status?: string; unavailable_sources?: string[]; failed_sources?: string[];
  language_profile?: { requested_language?: string | null; detected_language?: string | null };
};
type SpeechRecognitionLike = {
  lang: string; interimResults: boolean; maxAlternatives: number;
  onresult: ((event: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onerror: (() => void) | null; onend: (() => void) | null;
  start: () => void; stop: () => void;
};
type SpeechWindow = Window & {
  SpeechRecognition?: new () => SpeechRecognitionLike;
  webkitSpeechRecognition?: new () => SpeechRecognitionLike;
};
type AssistantPayload = { output_text?: string; grounding?: { citations?: Citation[] } };

async function request<T>(path: string, body: unknown): Promise<T> {
  const response = await fetch(path, {
    method: "POST", credentials: "same-origin", cache: "no-store",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify(body),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = data?.detail?.message || data?.detail?.code || data?.error;
    throw new Error(typeof detail === "string" ? detail : `Search request failed (${response.status})`);
  }
  return data as T;
}

const suggestions = [
  "Latest developments in artificial intelligence",
  "Global renewable energy investment trends",
  "How quantum computing works",
  "Semiconductor supply chain and manufacturing",
];

export default function SearchHome() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<Result[]>([]);
  const [answer, setAnswer] = useState("");
  const [citations, setCitations] = useState<Citation[]>([]);
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState("Search the web and ORIOM7's indexed knowledge.");
  const [listening, setListening] = useState(false);\n  const [speechLanguage, setSpeechLanguage] = useState("");
  const [answerLanguage, setAnswerLanguage] = useState("en-US");
  const recognition = useRef<SpeechRecognitionLike | null>(null);

  function startVoiceSearch() {
    const browser = window as SpeechWindow;
    const Recognition = browser.SpeechRecognition || browser.webkitSpeechRecognition;
    if (!Recognition) {
      setStatus("Voice input is not available in this browser. You can still type or use your device's dictation feature.");
      return;
    }
    const session = new Recognition();
    recognition.current = session;
    session.lang = speechLanguage.trim() || navigator.language || "en-US";
    session.interimResults = false;
    session.maxAlternatives = 1;
    session.onresult = event => {
      const transcript = event.results[0]?.[0]?.transcript?.trim();
      if (transcript) {
        setQuery(transcript);
        setStatus("Voice query captured. Starting search…");
        void search(undefined, transcript);
      }
    };
    session.onerror = () => {
      setListening(false);
      setStatus("Voice input could not be completed. Please try again or type your search.");
    };
    session.onend = () => setListening(false);
    setListening(true);
    setStatus("Listening… speak your search naturally.");
    session.start();
  }

  function stopVoiceSearch() {
    recognition.current?.stop();
    setListening(false);
  }

  function speakAnswer() {
    if (!answer || !("speechSynthesis" in window)) {
      setStatus("Spoken playback is not available in this browser.");
      return;
    }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(answer);
    utterance.lang = answerLanguage;
    window.speechSynthesis.speak(utterance);
  }

  async function search(event?: FormEvent, suggested?: string) {
    event?.preventDefault();
    const clean = (suggested ?? query).trim();
    if (!clean || busy) return;
    setQuery(clean); setBusy(true); setAnswer(""); setCitations([]); setResults([]);
    setStatus("Searching configured sources…");
    try {
      const found = await request<SearchPayload>("/api/research/search", {
        query: clean, sources: ["oriom7_index", "external"], limit: 10,
      });
      setResults(found.results || []);\n      setAnswerLanguage(found.language_profile?.detected_language || found.language_profile?.requested_language || navigator.language || "en-US");
      const unavailable = found.unavailable_sources || [];
      const failed = found.failed_sources || [];
      setStatus(unavailable.length || failed.length
        ? `Partial results. Unavailable: ${unavailable.join(", ") || "none"}; failed: ${failed.join(", ") || "none"}.`
        : `${found.results?.length || 0} results found.`);
      try {
        const synthesis = await request<AssistantPayload>("/api/research/assistant", {
          input: clean, mode: "research", max_output_tokens: 1200,
          grounding: { search: true, minimum_sources: 1 },
        });
        setAnswer(synthesis.output_text || "");
        setCitations(synthesis.grounding?.citations || []);
      } catch (error) {
        setStatus(`Search results loaded. AI synthesis unavailable: ${error instanceof Error ? error.message : "unknown error"}`);
      }
      if (!(found.results || []).length) setStatus("No results returned. Check source configuration and try a different query.");
    } catch (error) {
      setStatus(error instanceof Error ? error.message : "ORIOM7 could not complete the search.");
    } finally { setBusy(false); }
  }

  return (
    <div className="search-home">
      <header className="site-header search-header">
        <a className="brand" href="/" aria-label="ORIOM7 home">ORIOM7</a>
        <span className="header-caption">Universal search & intelligence</span>
        <nav aria-label="Main navigation">
          <a href="/research">Research workspace</a>
          <a href="/research/review">Evidence centre</a>
          <a href="/settings">Accessibility</a>
        </nav>
      </header>

      <main id="main-content">
        <section className="search-hero" aria-labelledby="search-title">
          <p className="eyebrow">DISCOVER · UNDERSTAND · VERIFY</p>
          <h1 id="search-title">Ask anything. Explore everything.</h1>
          <p className="search-subtitle">Search the web, explore connected knowledge and investigate answers with evidence.</p>
          <form className="search-box" onSubmit={search}>
            <label className="sr-only" htmlFor="oriom-query">What would you like to find?</label>
            <textarea id="oriom-query" value={query} onChange={e => setQuery(e.target.value)}
              placeholder="What would you like to know?" rows={2} maxLength={2000} />
            <div className="search-box-footer">
              <span className="muted">Web search + AI research</span>
              <div className="search-actions">\n                <label className="speech-language-label">Speech language (optional)\n                  <input type="text" value={speechLanguage} onChange={event => setSpeechLanguage(event.target.value)} placeholder="e.g. sw-KE" aria-label="Speech recognition language tag" />\n                </label>
                <button type="button" className="secondary-button" onClick={listening ? stopVoiceSearch : startVoiceSearch}
                  aria-pressed={listening} disabled={busy}>
                  {listening ? "Stop listening" : "Speak search"}
                </button>
                <button className="primary-button" type="submit" disabled={busy || !query.trim()}>
                  {busy ? "Searching…" : "Search ORIOM7"}
                </button>
              </div>
            </div>
          </form>
          <p className="status search-status" role="status" aria-live="polite">{status}</p>
          {!results.length && !answer && <div className="suggestion-list" aria-label="Suggested searches">
            {suggestions.map(item => <button key={item} type="button" onClick={() => search(undefined, item)}>{item}</button>)}
          </div>}
        </section>

        {(answer || results.length > 0) && <section className="search-output" aria-label="Search results">
          {answer && <article className="search-answer">
            <p className="eyebrow">ORIOM7 AI RESPONSE</p>
            <h2>Answer</h2>
            <div className="research-answer">{answer}</div>\n            <button type="button" className="secondary-button" onClick={speakAnswer}>Read answer aloud</button>
            {citations.length > 0 && <div className="citation-list"><h3>Evidence references</h3>
              {citations.map(c => <a key={c.id} href={c.url} target="_blank" rel="noreferrer"><strong>[{c.id}]</strong> {c.title}</a>)}
            </div>}
          </article>}
          <section className="search-results-list" aria-labelledby="web-results-title">
            <div className="workspace-section-heading"><div><p className="eyebrow">DISCOVERED SOURCES</p><h2 id="web-results-title">Search results</h2></div><span className="count-pill">{results.length}</span></div>
            {results.length ? results.map((item, index) => <article className="search-result" key={item.id || item.url}>
              <p className="result-meta">{item.provider || item.source_type || "ORIOM7"} · Result {index + 1}</p>
              <h3><a href={item.url} target="_blank" rel="noreferrer">{item.title}</a></h3>
              <p>{item.snippet || "No description was provided by this source."}</p>
              <a className="result-url" href={item.url} target="_blank" rel="noreferrer">{item.url}</a>
            </article>) : <p>No source results were returned.</p>}
          </section>
        </section>}
      </main>
      <footer className="search-footer">ORIOM7 · Search with context. Research with evidence. Verify before you rely.</footer>
    </div>
  );
}
