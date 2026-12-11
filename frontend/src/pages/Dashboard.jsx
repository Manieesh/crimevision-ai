import { Activity, Camera, Cpu, Fingerprint, Shield } from "lucide-react";
import MetricCard from "../components/MetricCard.jsx";
import PipelineStatus from "../components/PipelineStatus.jsx";

export default function Dashboard({ health, onOpenVideo, job }) {
  return <main className="main-content">
    <section className="welcome"><div>
      <div className="eyebrow"><span/> INTELLIGENT VIDEO ANALYTICS</div>
      <h1>Surveillance <em>intelligence.</em></h1>
      <p>Context-aware interaction and temporal behaviour analysis for CCTV video.</p>
    </div><div className="welcome-chip"><Shield size={16}/> Research environment</div></section>
    <section className="metrics-grid">
      <MetricCard icon={Camera} label="Detection engine" value="YOLOv8n" note="PRETRAINED"/>
      <MetricCard icon={Fingerprint} label="Object tracking" value="ByteTrack" note="TRACK IDS"/>
      <MetricCard icon={Activity} label="Interaction model" value="Spatial + time" note="HEURISTIC"/>
      <MetricCard icon={Cpu} label="Compute device" value="CPU" note="LOCAL INFERENCE"/>
    </section>
    <section className="workspace-grid">
      <article className="panel upload-panel">
        <div className="panel-heading"><div><div className="section-kicker">START HERE</div><h2>Analyse a CCTV video</h2></div><span className="step-pill">STEP 01</span></div>
        <p className="page-description">Upload a video to run object detection, tracking and interaction candidate extraction.</p>
        <button className="primary-button" onClick={onOpenVideo}> <Camera size={16}/> Open video analysis</button>
        {health === "offline" && <p className="inline-warning">Backend is offline. Start the API server first.</p>}
        {job && <div className="dashboard-job"><b>Latest run:</b> {job.filename} <span className={"result-status " + job.status}>{job.status.toUpperCase()}</span></div>}
      </article>
      <PipelineStatus/>
    </section>
    <footer className="footer"><span>CCITAD — Context-Aware Intelligent Surveillance</span><span>Manieesh Kumar R · URK24CS9002</span><span>Experimental research prototype</span></footer>
  </main>;
}
