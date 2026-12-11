import { useRef, useState } from "react";
import { AlertTriangle, ArrowUpRight, Clock3, Download, FileVideo2, Gauge, Play, RefreshCw, Shield, UploadCloud, Video, X, Zap, CheckCircle2, Activity } from "lucide-react";
import { api } from "../services/api.js";

export default function VideoAnalysis({ health, job, setJob }) {
  const inputRef = useRef(null);
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);

  function chooseFile(next) {
    if (!next) return;
    const allowed = [".mp4", ".avi", ".mov", ".mkv", ".mpeg", ".mpg"];
    const ext = next.name.slice(next.name.lastIndexOf(".")).toLowerCase();
    if (!allowed.includes(ext)) return setError("Choose an MP4, AVI, MOV, MKV or MPEG video.");
    if (next.size > 500 * 1024 * 1024) return setError("Maximum upload size is 500 MB.");
    setError(""); setFile(next); setJob(null);
  }

  async function startAnalysis() {
    if (!file) return;
    setBusy(true); setError(""); setJob(null);
    try {
      const data = await api.uploadVideo(file);
      setJob({ job_id: data.job_id, status: "queued", filename: file.name, message: "Video uploaded. Waiting for analysis." });
    } catch (e) {
      setError(e.message || "Unable to connect to backend.");
    } finally { setBusy(false); }
  }

  function reset() {
    setFile(null); setJob(null); setError("");
    if (inputRef.current) inputRef.current.value = "";
  }

  const videoUrl = job?.video_url ? api.baseUrl + job.video_url : "";
  const csvUrl = job?.csv_url ? api.baseUrl + job.csv_url : "";
  const statusLabel = job?.status === "completed" ? "Analysis complete" : job?.status === "failed" ? "Analysis failed" : job?.status === "running" ? "Processing video" : job?.status === "queued" ? "Queued for processing" : "Awaiting video";

  return <main className="main-content">
    <section className="page-heading"><div><div className="section-kicker">VIDEO WORKSPACE / 01</div><h1>Video analysis</h1><p>Upload CCTV footage and inspect the annotated detection and interaction output.</p></div><span className={"result-status " + (job?.status || "idle")}>{job?.status ? job.status.toUpperCase() : "NO ACTIVE JOB"}</span></section>
    <section className="workspace-grid">
      <article className="panel upload-panel">
        <div className="panel-heading"><div><div className="section-kicker">INPUT SOURCE</div><h2>Select video</h2></div><span className="step-pill">MAX 500 MB</span></div>
        <div className={"dropzone " + (dragging ? "dragging" : "") + (file ? " has-file" : "")}
          onDragOver={e => {e.preventDefault();setDragging(true);}}
          onDragLeave={() => setDragging(false)}
          onDrop={e => {e.preventDefault();setDragging(false);chooseFile(e.dataTransfer.files?.[0]);}}>
          <input ref={inputRef} type="file" accept="video/*,.mkv" hidden onChange={e => chooseFile(e.target.files?.[0])}/>
          <div className="upload-icon"><UploadCloud size={25}/></div>
          {file ? <><b className="file-name">{file.name}</b><span>{(file.size / (1024*1024)).toFixed(1)} MB · Ready to analyse</span></> : <><b>Drop surveillance footage here</b><span>or <button className="text-button" onClick={() => inputRef.current?.click()}>browse files</button></span><small>MP4, AVI, MOV, MKV · Up to 500 MB</small></>}
        </div>
        <div className="upload-meta"><span><FileVideo2 size={15}/> Video file</span><span><Zap size={14}/> CPU compatible</span><span><Shield size={14}/> Local processing</span></div>
        <div className="action-row">
          <button className="primary-button" disabled={!file || busy || health !== "online"} onClick={startAnalysis}>{busy ? <><RefreshCw className="spin" size={16}/> Uploading</> : <><Play size={16} fill="currentColor"/> Run analysis</>}</button>
          <button className="secondary-button" onClick={reset} disabled={busy}>Reset</button>
        </div>
        {health === "offline" && <div className="inline-warning"><AlertTriangle size={15}/> Start the backend API server to enable analysis.</div>}
        {error && <div className="inline-error"><X size={15}/>{error}</div>}
      </article>
      <article className="panel result-summary">
        <div className="result-panel-head"><b><Gauge size={16}/> Run summary</b><Clock3 size={15} className="subtle"/></div>
        <div className="summary-status"><span className={"big-status " + (job?.status || "idle")}>{job?.status === "completed" ? <CheckCircle2/> : job?.status === "failed" ? <AlertTriangle/> : <Activity/>}</span><div><b>{statusLabel}</b><small>{job?.filename || "No video selected"}</small></div></div>
        <div className="summary-divider"/>
        <div className="summary-row"><span>Interaction candidates</span><b>{job?.status === "completed" ? job.candidate_count : "—"}</b></div>
        <div className="summary-row"><span>Engine</span><b>YOLOv8n / CPU</b></div>
        <div className="summary-row"><span>Tracker</span><b>ByteTrack</b></div>
        {job?.message && <p className={"job-message " + (job.status === "failed" ? "failed" : "")}>{job.message}</p>}
        {csvUrl && <a className="download-button" href={csvUrl} download><Download size={15}/> Download interaction CSV</a>}
      </article>
    </section>
    <section className="panel result-video-section">
      <div className="result-panel-head"><b><Video size={16}/> Annotated output video</b>{videoUrl && <a href={videoUrl} target="_blank" rel="noreferrer">Open video <ArrowUpRight size={13}/></a>}</div>
      {videoUrl ? <video controls src={videoUrl}/> : <div className="video-placeholder"><div className="play-orbit"><Play size={22}/></div><b>Analysis preview will appear here</b><span>Run a video analysis to view annotated output.</span></div>}
    </section>
    <footer className="footer"><span>CCITAD / Video analysis</span><span>Local CPU inference</span></footer>
  </main>;
}
