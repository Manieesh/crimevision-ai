export default function MetricCard({ icon: Icon, label, value, note }) {
  return <article className="metric-card">
    <div className="metric-top"><span className="metric-icon"><Icon size={17}/></span><span>{note}</span></div>
    <div className="metric-value">{value}</div><div className="metric-label">{label}</div>
  </article>;
}
