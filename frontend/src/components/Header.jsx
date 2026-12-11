import { RefreshCw } from "lucide-react";

const titles = {
  dashboard: "Dashboard",
  video: "Video analysis",
  interaction: "Interaction analysis",
  temporal: "Temporal features",
};

export default function Header({ page, onRefresh }) {
  return <header className="topbar">
    <div className="breadcrumb">CCITAD <span>/</span> <b>{titles[page] || "Dashboard"}</b></div>
    <div className="top-actions"><button className="header-refresh" onClick={onRefresh} title="Check backend connection"><RefreshCw size={14}/> Check engine</button><span className="local-tag">LOCAL SESSION</span><div className="avatar">MK</div></div>
  </header>;
}
