import GlobalScaleDashboard from "../../components/GlobalScaleDashboard";

export default function GlobalScalePage() {
  return (
    <main className="developer-shell">
      <header className="site-header">
        <a className="brand" href="/">ORIOM7</a>
        <span className="header-caption">Global Scale Engine</span>
        <a className="workspace-link" href="/developer">Developer platform</a>
      </header>
      <GlobalScaleDashboard />
    </main>
  );
}
