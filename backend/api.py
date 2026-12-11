"""Local FastAPI bridge between the CCITAD web dashboard and CV pipeline.

Run from the repository root:
    uvicorn backend.api:app --host 127.0.0.1 --port 8000
"""
from __future__ import annotations

import csv
import shutil
import subprocess
import sys
import threading
import uuid
from pathlib import Path
from typing import Any

from fastapi import BackgroundTasks, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parents[1]
UPLOAD_DIR = ROOT / "datasets" / "uploads"
VIDEO_DIR = ROOT / "outputs" / "videos"
LOG_DIR = ROOT / "outputs" / "logs"
JOB_VIDEO_DIR = VIDEO_DIR / "jobs"
JOB_LOG_DIR = LOG_DIR / "jobs"
MAX_UPLOAD_BYTES = 500 * 1024 * 1024
ALLOWED_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".mpeg", ".mpg"}

for directory in (UPLOAD_DIR, VIDEO_DIR, LOG_DIR, JOB_VIDEO_DIR, JOB_LOG_DIR):
    directory.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="CCITAD Local API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.mount("/media", StaticFiles(directory=str(VIDEO_DIR)), name="media")
app.mount("/logs", StaticFiles(directory=str(LOG_DIR)), name="logs")

jobs: dict[str, dict[str, Any]] = {}
job_lock = threading.Lock()


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "CCITAD local analysis API"}


def _run_job(job_id: str, input_path: Path) -> None:
    with job_lock:
        jobs[job_id]["status"] = "running"
        jobs[job_id]["message"] = "Running YOLOv8n, ByteTrack and interaction analysis."

    command = [
        sys.executable, "-m", "backend.interaction_demo",
        "--source", str(input_path), "--no-preview",
    ]
    try:
        process = subprocess.run(
            command, cwd=ROOT, capture_output=True, text=True, timeout=60 * 60
        )
        if process.returncode != 0:
            detail = (process.stderr or process.stdout or "Pipeline failed.")[-5000:]
            jobs[job_id].update(status="failed", message=detail)
            return

        source_video = VIDEO_DIR / "ccitad_hoi_output.mp4"
        source_csv = LOG_DIR / "interactions.csv"
        if not source_video.is_file() or not source_csv.is_file():
            raise RuntimeError("Pipeline finished but expected output files were not created.")

        target_video = JOB_VIDEO_DIR / f"{job_id}.mp4"
        target_csv = JOB_LOG_DIR / f"{job_id}.csv"
        shutil.copy2(source_video, target_video)
        shutil.copy2(source_csv, target_csv)

        with target_csv.open("r", newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))

        jobs[job_id].update(
            status="completed",
            message="Analysis completed.",
            candidate_count=len(rows),
            video_url=f"/media/jobs/{job_id}.mp4",
            csv_url=f"/logs/jobs/{job_id}.csv",
            stdout=process.stdout[-3000:],
        )
    except subprocess.TimeoutExpired:
        jobs[job_id].update(status="failed", message="Analysis exceeded the 60-minute limit.")
    except Exception as exc:
        jobs[job_id].update(status="failed", message=str(exc))


@app.post("/api/analyze")
async def analyze_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
) -> dict[str, str]:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(400, "Upload an MP4, AVI, MOV, MKV or MPEG video.")

    if any(job["status"] in {"queued", "running"} for job in jobs.values()):
        raise HTTPException(409, "An analysis is already running. Wait for it to finish.")

    job_id = uuid.uuid4().hex[:12]
    input_path = UPLOAD_DIR / f"{job_id}{suffix}"
    size = 0
    try:
        with input_path.open("wb") as destination:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_UPLOAD_BYTES:
                    destination.close()
                    input_path.unlink(missing_ok=True)
                    raise HTTPException(413, "Maximum video upload size is 500 MB.")
                destination.write(chunk)
    finally:
        await file.close()

    jobs[job_id] = {
        "job_id": job_id,
        "filename": Path(file.filename or "uploaded video").name,
        "status": "queued",
        "message": "Video uploaded. Waiting for analysis.",
        "candidate_count": 0,
    }
    background_tasks.add_task(_run_job, job_id, input_path)
    return {"job_id": job_id, "status": "queued"}


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str) -> dict[str, Any]:
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(404, "Analysis job not found. Jobs are stored in memory until the API restarts.")
    return job
