import { Activity, Info } from "lucide-react";

export default function TemporalAnalysis() {
  return <main className="main-content">
    <section className="page-heading"><div><div className="section-kicker">RESEARCH MODULE / 03</div><h1>Temporal features</h1><p>Review motion descriptors used to characterize tracked person behaviour.</p></div></section>
    <section className="panel research-panel">
      <div className="research-icon"><Activity size={22}/></div><h2>Temporal behaviour descriptors</h2>
      <p>The current temporal module extracts interpretable motion features from track histories. These are not yet learned anomaly scores.</p>
      <div className="research-grid"><div><b>Short-term features</b><span>Speed, path efficiency, turning and stationary fraction</span></div><div><b>Long-term features</b><span>Speed and normalized displacement over longer windows</span></div><div><b>Interaction context</b><span>Mean interaction candidate score</span></div><div><b>Current status</b><span>Feature extraction only; no trained temporal classifier</span></div></div>
      <div className="research-note"><Info size={17}/><span>Generate temporal_features.csv using the backend temporal demo. The dashboard will display actual temporal charts once a dedicated temporal API endpoint is implemented.</span></div>
    </section>
    <footer className="footer"><span>CCITAD / Temporal features</span><span>Feature extraction module</span></footer>
  </main>;
}
