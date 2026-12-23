import GlobalPortfolioDashboard from "../../components/GlobalPortfolioDashboard";

export default function GlobalPortfolioPage() {
  return (
    <main className="developer-shell">
      <header className="site-header">
        <a className="brand" href="/">ORIOM7</a>
        <span className="header-caption">Global Portfolio Intelligence</span>
        <a className="workspace-link" href="/global-scale">Global Scale Engine</a>
      </header>
      <GlobalPortfolioDashboard />
    </main>
  );
}
