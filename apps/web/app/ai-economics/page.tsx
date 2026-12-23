import AIModelEconomicsDashboard from "../../components/AIModelEconomicsDashboard";

export default function AIModelEconomicsPage() {
  return <main className="developer-shell">
    <header className="site-header">
      <a className="brand" href="/">ORIOM7</a>
      <span className="header-caption">AI Model Economics</span>
      <a className="workspace-link" href="/global-portfolio">Global Portfolio</a>
    </header>
    <AIModelEconomicsDashboard />
  </main>;
}
