import GlobalAIRegistry from "../../components/GlobalAIRegistry";

export default function GlobalAIPage() {
  return (
    <>
      <a className="skip-link" href="#global-ai-main">Skip to global AI registry</a>
      <main id="global-ai-main" className="research-shell">
        <header className="site-header">
          <a className="brand" href="/" aria-label="ORIOM7 home">ORIOM7</a>
          <span className="header-caption">GLOBAL AI REGISTRY</span>
          <a className="workspace-link" href="/research">Research intelligence</a>
          <a className="workspace-link" href="/labs">LAB OS</a>
          <a className="workspace-link" href="/">Home</a>
        </header>
        <GlobalAIRegistry />
      </main>
    </>
  );
}
