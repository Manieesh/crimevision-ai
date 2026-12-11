import { Fingerprint, Info } from "lucide-react";

export default function InteractionAnalysis() {
  return <main className="main-content">
    <section className="page-heading"><div><div className="section-kicker">RESEARCH MODULE / 02</div><h1>Interaction analysis</h1><p>Inspect the current human-object association methodology and its limitations.</p></div></section>
    <section className="panel research-panel">
      <div className="research-icon"><Fingerprint size={22}/></div><h2>Human-object interaction candidates</h2>
      <p>The current backend computes spatial proximity, overlap and temporal persistence to propose person-object candidate pairs.</p>
      <div className="research-grid"><div><b>Association method</b><span>Bounding-box edge distance and overlap</span></div><div><b>Temporal condition</b><span>Consecutive observation persistence</span></div><div><b>Assignment</b><span>One object assigned to at most one person</span></div><div><b>Interpretation</b><span>Candidate association only — not ownership or intent</span></div></div>
      <div className="research-note"><Info size={17}/><span>Run a video analysis from the Video Analysis page to generate the interaction CSV. A dedicated interactive candidate explorer will be added after the API exposes structured per-frame results.</span></div>
    </section>
    <footer className="footer"><span>CCITAD / Interaction analysis</span><span>Experimental heuristic module</span></footer>
  </main>;
}
