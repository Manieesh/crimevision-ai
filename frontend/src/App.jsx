import { useEffect, useMemo, useRef, useState } from "react";
import {
  Activity, AlertTriangle, ArrowUpRight, Camera, CheckCircle2, Clock3,
  Cpu, Download, FileVideo2, Fingerprint, Gauge, Layers3, Play, Radar,
  RefreshCw, Shield, UploadCloud, Video, X, Zap
} from "lucide-react";

const API = "http://127.0.0.1:8000";

function Metric({ icon: Icon, label, value, note }) {
  return <article className="metric-card">
    <div className="metric-top"><span className="metric-icon"><Icon size={17}/></span><span>{note}</span></div>
    <div className="metric-value">{value}</div><div className="metric-label">{label}</div>
  </article>;
}

export default function App() {
  const inputRef = useRef(null);
  const [file, setFile] = useState(null);
  const [job, setJob] = useState(null);
  const [busy, setBusy] = useState(false);
  const [health, setHealth] = useState("checking");
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);

  useEffect(() => {
    fetch(API + "/api/health").then(r => {
      if (!r.ok) throw new Error("API unavailable");
      return r.json();
    }).then(() => setHealth("online")).catch(() => setHealth("offline"));
  }, []);

  useEffect(() => {
    if (!job?.job_id || !["queued", "running"].includes(job.status)) return;
    const timer = setInterval(async () => {
      try {
        const response = await fetch(API + "/api/jobs/" + job.job_id);
        const data = await response.json();
        setJob(data);
        if (["completed", "failed"].includes(data.status)) setBusy(false);
      } catch {
        setError("Lost connection to the local analysis API.");
        setBusy(false);
      }
    }, 1800);
    return () => clearInterval(timer);
  }, [job?.job_id, job?.status]);

  const videoUrl = useMemo(() => job?.video_url ? API + job.video_url : "", [job]);
  const csvUrl = useMemo(() => job?.csv_url ? API + job.csv_url : "", [job]);

  function chooseFile(next) {
    if (!next) return;
    const allowed = [".mp4", ".avi", ".mov", ".mkv", ".mpeg", ".mpg"];
    const ext = next.name.slice(next.name.lastIndexOf(".")).toLowerCase();
    if (!allowed.includes(ext)) {
      setError("Choose an MP4, AVI, MOV, MKV or MPEG video.");
      return;
    }
    if (next.size > 500 * 1024 * 1024) {
      setError("Maximum upload size is 500 MB.");
      return;
    }
    setError("");
    setFile(next);
    setJob(null);
  }

  async function startAnalysis() {
    if (!file) return;
    setBusy(true);
    setError("");
    setJob(null);
    const form = new FormData();
    form.append("file", file);
    try {
      const response = await fetch(API + "/api/analyze", { method: "POST", body: form });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Could not start analysis.");
      setJob({ job_id: data.job_id, status: "queued", filename: file.name, message: "Video uploaded. Waiting for analysis." });
    } catch (e) {
      setError(e.message || "Unable to connect to the backend.");
      setBusy(false);
    }
  }

  function reset() {
    setFile(null);
    setJob(null);
    setError("");
    setBusy(false);
    if (inputRef.current) inputRef.current.value = "";
  }

  const statusLabel = job?.status === "completed" ? "Analysis complete" :
    job?.status === "failed" ? "Analysis failed" :
    job?.status === "running" ? "Processing video" :
    job?.status === "queued" ? "Queued for processing" : "Awaiting video";

  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark"><Radar size={22}/></div><div><b>CCITAD</b><small>RESEARCH CONSOLE</small></div></div>
      <div className="side-label">WORKSPACE</div>
      <div className="nav-item active"><Layers3 size={17}/> Overview <span className="nav-dot"/></div>
      <div className="nav-item muted"><Video size={17}/> Video analysis</div>
      <div className="nav-item muted"><Fingerprint size={17}/> Interaction analysis</div>
      <div className="nav-item muted"><Activity size={17}/> Temporal features</div>
      <div className="side-spacer"/>
      <div className="system-card">
        <div className="system-head"><span className={"status-dot " + (health === "online" ? "online" : "")}/><b>LOCAL ENGINE</b></div>
        <div className="system-status">{health === "online" ? "Connected" : health === "offline" ? "Not connected" : "Checking..."}</div>
        <small>YOLOv8n · ByteTrack · CPU</small>
      </div>
      <div className="side-footer">CCITAD v0.1.0 <span>•</span> Research prototype</div>
    </aside>

    <main className="main-content">
      <header className="topbar">
        <div className="breadcrumb">Workspace <span>/</span> <b>Overview</b></div>
        <div className="top-actions"><span className="local-tag"><span className="status-dot online"/> LOCAL SESSION</span><div className="avatar">MK</div></div>
      </header>

      <section className="welcome">
        <div><div className="eyebrow"><span/> INTELLIGENT VIDEO ANALYTICS</div>
          <h1>Surveillance <em>intelligence.</em></h1>
          <p>Context-aware interaction and temporal behaviour analysis for CCTV video.</p>
        </div>
        <div className="welcome-chip"><Shield size={16}/> Research environment</div>
      </section>

      <section className="metrics-grid">
        <Metric icon={Camera} label="Detection engine" value="YOLOv8n" note="PRETRAINED"/>
        <Metric icon={Fingerprint} label="Object tracking" value="ByteTrack" note="PERSISTENT IDS"/>
        <Metric icon={Activity} label="Interaction model" value="Spatial + time" note="HEURISTIC"/>
        <Metric icon={Cpu} label="Compute device" value="CPU" note="LOCAL INFERENCE"/>
      </section>

      <section className="workspace-grid">
        <article className="panel upload-panel">
          <div className="panel-heading"><div><div className="section-kicker">01 / INPUT SOURCE</div><h2>Video analysis</h2></div><span className="step-pill">UPLOAD</span></div>
          <div className={"dropzone " + (dragging ? "dragging" : "") + (file ? " has-file" : "")}
            onDragOver={e => {e.preventDefault();setDragging(true);}}
            onDragLeave={() => setDragging(false)}
            onDrop={e => {e.preventDefault();setDragging(false);chooseFile(e.dataTransfer.files?.[0]);}}>
            <input ref={inputRef} type="file" accept="video/*,.mkv" hidden onChange={e => chooseFile(e.target.files?.[0])}/>
            <div className="upload-icon"><UploadCloud size={25}/></div>
            {file ? <><b className="file-name">{file.name}</b><span>{(file.size / (1024*1024)).toFixed(1)} MB · Ready to analyse</span></> :
              <><b>Drop surveillance footage here</b><span>or <button className="text-button" onClick={() => inputRef.current?.click()}>browse files</button></span><small>MP4, AVI, MOV, MKV · Up to 500 MB</small></>}
          </div>
          <div className="upload-meta"><span><FileVideo2 size={15}/> Video file</span><span><Zap size={14}/> CPU compatible</span><span><Shield size={14}/> Local processing</span></div>
          <div className="action-row">
            <button className="primary-button" disabled={!file || busy || health !== "online"} onClick={startAnalysis}>
              {busy ? <><RefreshCw className="spin" size={16}/> Processing</> : <><Play size={16} fill="currentColor"/> Run analysis</>}
            </button>
            <button className="secondary-button" onClick={reset} disabled={busy}>Reset</button>
          </div>
          {health === "offline" && <div className="inline-warning"><AlertTriangle size={15}/> Start the CCITAD API server to enable analysis.</div>}
          {error && <div className="inline-error"><X size={15}/>{error}</div>}
        </article>

        <article className="panel pipeline-panel">
          <div className="panel-heading"><div><div className="section-kicker">02 / PROCESSING PIPELINE</div><h2>Analysis workflow</h2></div><span className="live-indicator"><i/> LIVE ARCHITECTURE</span></div>
          <div className="pipeline">
            <div className="pipeline-node"><div className="node-icon"><Camera size={18}/></div><div><b>Video input</b><small>Uploaded CCTV footage</small></div><CheckCircle2 size={16} className="node-check"/></div>
            <div className="pipe-line"/>
            <div className="pipeline-node"><div className="node-icon"><Radar size={18}/></div><div><b>YOLOv8n + ByteTrack</b><small>Object detection & identity tracking</small></div><CheckCircle2 size={16} className="node-check"/></div>
            <div className="pipe-line"/>
            <div className="pipeline-node"><div className="node-icon"><Fingerprint size={18}/></div><div><b>Human-object interaction</b><small>Spatial association + persistence</small></div><span className="node-state">HEURISTIC</span></div>
            <div className="pipe-line"/>
            <div className="pipeline-node"><div className="node-icon"><Activity size={18}/></div><div><b>Temporal descriptors</b><small>Motion & interaction features</small></div><span className="node-state pending">NEXT STAGE</span></div>
            <div className="pipe-line"/>
            <div className="pipeline-node future"><div className="node-icon"><AlertTriangle size={18}/></div><div><b>Open-set anomaly scoring</b><small>Planned research module</small></div><span className="node-state pending">PLANNED</span></div>
          </div>
          <div className="pipeline-foot"><span><span className="status-dot online"/> Pipeline architecture</span><span>v0.1 baseline</span></div>
        </article>
      </section>

      <section className="results-section">
        <div className="results-title"><div><div className="section-kicker">03 / OUTPUT & OBSERVABILITY</div><h2>Analysis results</h2></div><span className={"result-status " + (job?.status || "idle")}>{job?.status === "completed" ? "● COMPLETED" : job?.status === "failed" ? "● FAILED" : job?.status === "running" ? "● RUNNING" : job?.status === "queued" ? "● QUEUED" : "● NO ACTIVE JOB"}</span></div>
        <div className="results-grid">
          <article className="panel result-video">
            <div className="result-panel-head"><b><Video size={16}/> Annotated video</b>{job?.status === "completed" && <a href={videoUrl} target="_blank" rel="noreferrer">Open video <ArrowUpRight size={13}/></a>}</div>
            {videoUrl ? <video controls src={videoUrl} /> : <div className="video-placeholder"><div className="play-orbit"><Play size={22}/></div><b>Analysis preview will appear here</b><span>Upload a video and run the pipeline to inspect annotated output.</span></div>}
          </article>
          <article className="panel result-summary">
            <div className="result-panel-head"><b><Gauge size={16}/> Run summary</b><Clock3 size={15} className="subtle"/></div>
            <div className="summary-status"><span className={"big-status " + (job?.status || "idle")}>{job?.status === "completed" ? <CheckCircle2/> : job?.status === "failed" ? <AlertTriangle/> : <Activity/>}</span><div><b>{statusLabel}</b><small>{job?.filename || "No video selected"}</small></div></div>
            <div className="summary-divider"/>
            <div className="summary-row"><span>Interaction candidates</span><b>{job?.status === "completed" ? job.candidate_count : "—"}</b></div>
            <div className="summary-row"><span>Processing engine</span><b>YOLOv8n / CPU</b></div>
            <div className="summary-row"><span>Tracker</span><b>ByteTrack</b></div>
            {job?.message && <p className={"job-message " + (job.status === "failed" ? "failed" : "")}>{job.message}</p>}
            {csvUrl && <a className="download-button" href={csvUrl} download><Download size={15}/> Download interaction CSV</a>}
          </article>
        </div>
      </section>

      <footer className="footer"><span>CCITAD — Context-Aware Intelligent Surveillance</span><span>Manieesh Kumar R <i>·</i> URK24CS9002</span><span>Experimental research prototype · Not a threat classifier</span></footer>
    </main>
  </div>;
}
