import { Activity, AlertTriangle, Camera, CheckCircle2, Fingerprint, Radar } from "lucide-react";

const stages = [
  { icon: Camera, title: "Video input", detail: "Uploaded CCTV footage", state: "ready" },
  { icon: Radar, title: "YOLOv8n + ByteTrack", detail: "Object detection and identity tracking", state: "ready" },
  { icon: Fingerprint, title: "Human-object interaction", detail: "Spatial association and persistence", state: "heuristic" },
  { icon: Activity, title: "Temporal descriptors", detail: "Motion and interaction features", state: "planned" },
  { icon: AlertTriangle, title: "Open-set anomaly scoring", detail: "Research module not implemented yet", state: "planned" },
];

export default function PipelineStatus() {
  return <article className="panel pipeline-panel">
    <div className="panel-heading"><div><div className="section-kicker">PROCESSING PIPELINE</div><h2>Analysis workflow</h2></div><span className="live-indicator"><i/> ARCHITECTURE</span></div>
    <div className="pipeline">{stages.map(({ icon: Icon, title, detail, state }, index) => <div key={title}>
      <div className={"pipeline-node " + (state === "planned" ? "future" : "")}>
        <div className="node-icon"><Icon size={18}/></div><div><b>{title}</b><small>{detail}</small></div>
        {state === "ready" ? <CheckCircle2 size={16} className="node-check"/> : <span className={"node-state " + (state === "planned" ? "pending" : "")}>{state.toUpperCase()}</span>}
      </div>
      {index < stages.length - 1 && <div className="pipe-line"/>}
    </div>)}</div>
    <div className="pipeline-foot"><span><span className="status-dot online"/> Current prototype architecture</span><span>v0.2</span></div>
  </article>;
}
