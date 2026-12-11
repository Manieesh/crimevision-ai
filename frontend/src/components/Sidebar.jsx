import { Activity, Fingerprint, Layers3, Radar, Video } from "lucide-react";

const links = [
  { id: "dashboard", label: "Dashboard", icon: Layers3 },
  { id: "video", label: "Video analysis", icon: Video },
  { id: "interaction", label: "Interaction analysis", icon: Fingerprint },
  { id: "temporal", label: "Temporal features", icon: Activity },
];

export default function Sidebar({ page, onNavigate, health }) {
  return <aside className="sidebar">
    <div className="brand"><div className="brand-mark"><Radar size={22}/></div><div><b>CCITAD</b><small>RESEARCH CONSOLE</small></div></div>
    <div className="side-label">WORKSPACE</div>
    {links.map(({ id, label, icon: Icon }) =>
      <button key={id} className={"nav-item nav-button " + (page === id ? "active" : "muted")} onClick={() => onNavigate(id)}>
        <Icon size={17}/>{label}{page === id && <span className="nav-dot"/>}
      </button>
    )}
    <div className="side-spacer"/>
    <div className="system-card">
      <div className="system-head"><span className={"status-dot " + (health === "online" ? "online" : "")}/><b>LOCAL ENGINE</b></div>
      <div className="system-status">{health === "online" ? "Connected" : health === "offline" ? "Not connected" : "Checking..."}</div>
      <small>YOLOv8n · ByteTrack · CPU</small>
    </div>
    <div className="side-footer">CCITAD v0.2.0 <span>•</span> Research prototype</div>
  </aside>;
}
