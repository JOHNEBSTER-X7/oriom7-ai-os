import DeveloperConsole from "../../components/DeveloperConsole";

export default function DeveloperPage() {
  return (
    <>
      <a className="skip-link" href="#developer-main">Skip to developer console</a>
      <main id="developer-main" className="developer-shell">
        <header className="site-header">
          <a className="brand" href="/" aria-label="ORIOM7 home">ORIOM7</a>
          <span className="header-caption">Developer platform</span>
          <a className="workspace-link" href="/research">Research workspace</a>
        </header>
        <DeveloperConsole />
      </main>
    </>
  );
}
