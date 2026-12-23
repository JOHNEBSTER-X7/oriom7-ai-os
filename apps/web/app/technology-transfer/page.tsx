import TechnologyTransferExchange from "../../components/TechnologyTransferExchange";

export default function TechnologyTransferPage() {
  return (
    <main className="developer-shell">
      <header className="site-header">
        <a className="brand" href="/">ORIOM7</a>
        <span className="header-caption">Global Technology Transfer Exchange</span>
        <a className="workspace-link" href="/global-portfolio">Global Portfolio Intelligence</a>
      </header>
      <TechnologyTransferExchange />
    </main>
  );
}
