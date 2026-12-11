import { useCallback, useEffect, useState } from "react";
import { AlertTriangle } from "lucide-react";
import Sidebar from "./components/Sidebar.jsx";
import Header from "./components/Header.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import VideoAnalysis from "./pages/VideoAnalysis.jsx";
import InteractionAnalysis from "./pages/InteractionAnalysis.jsx";
import TemporalAnalysis from "./pages/TemporalAnalysis.jsx";
import { api } from "./services/api.js";

export default function App() {
  const [page, setPage] = useState("dashboard");
  const [health, setHealth] = useState("checking");
  const [job, setJob] = useState(null);

  const checkHealth = useCallback(async () => {
    try { await api.health(); setHealth("online"); }
    catch { setHealth("offline"); }
  }, []);

  useEffect(() => { checkHealth(); }, [checkHealth]);

  useEffect(() => {
    if (!job?.job_id || !["queued", "running"].includes(job.status)) return;
    const timer = window.setInterval(async () => {
      try {
        const latest = await api.getJob(job.job_id);
        setJob(latest);
      } catch (error) {
        setJob(current => current ? { ...current, status: "failed", message: error.message } : current);
      }
    }, 1800);
    return () => window.clearInterval(timer);
  }, [job?.job_id, job?.status]);

  let content;
  if (page === "video") content = <VideoAnalysis health={health} job={job} setJob={setJob}/>;
  else if (page === "interaction") content = <InteractionAnalysis/>;
  else if (page === "temporal") content = <TemporalAnalysis/>;
  else content = <Dashboard health={health} job={job} onOpenVideo={() => setPage("video")}/>;

  return <div className="app-shell">
    <Sidebar page={page} onNavigate={setPage} health={health}/>
    <div className="app-main">
      <Header page={page} onRefresh={checkHealth}/>
      {health === "offline" && <div className="global-notice"><AlertTriangle size={15}/> Backend API is offline. Start it with <code>uvicorn backend.api:app --host 127.0.0.1 --port 8000</code>.</div>}
      {content}
    </div>
  </div>;
}
