import WearableSearchDemo from "../../components/WearableSearchDemo";
import WearableAssistant from "../../components/WearableAssistant";

export default function WearablePage() {
  return (
    <>
      <a className="skip-link" href="#wearable-main">Skip to wearable search</a>
      <main id="wearable-main" className="research-shell">
        <header className="site-header">
          <a className="brand" href="/" aria-label="ORIOM7 home">ORIOM7</a>
          <span className="header-caption">DRAGO X wearable experience</span>
          <a className="workspace-link" href="/research">Research workspace</a>
        </header>
        <section className="research-intro">
          <p className="eyebrow">DRAGO X PROTOCOL · ORIOM7 AI</p>
          <h1>Business intelligence, brought to your wrist.</h1>
          <p>This is an early companion-web prototype for the proposed DRAGO X smartwatch experience. It tests compact, source-linked ORIOM7 search before any watch hardware or production integration.</p>
        </section>
        <WearableAssistant />
        <WearableSearchDemo />
        <p className="research-disclaimer">Development status: search adapter and companion page prototype. Voice capture, watch firmware/UI, live treasury data, tenant-specific private document retrieval and transaction execution are not implemented here. Do not use this page to make financial or operational decisions.</p>
      </main>
    </>
  );
}
