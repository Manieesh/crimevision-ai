# CCITAD — Context-Aware Intelligent Surveillance

Research prototype for **Context-Aware Human-Object Interaction and Temporal Feature Fusion for Open-Set Anomaly Detection in Surveillance Videos**.

Author: Manieesh Kumar R  
Register Number: URK24CS9002

## Current prototype

**v0.1 — Object detection and multi-object tracking**
- Pretrained YOLOv8n object detection
- ByteTrack identity tracking
- Bounding-box and trajectory visualization
- Annotated video export
- Frame-level detection CSV export

This is an engineering baseline, not the final research contribution. It does not yet infer ownership or semantic relationships between people and objects, and it does not claim to detect anomalies.

## Hardware-aware setup

Initial development target: Windows, VS Code, Intel Iris Xe integrated graphics, 8 GB RAM.

The prototype runs on CPU by default. It uses a small pretrained model and a modest inference image size. Large-scale training should be performed on a suitable cloud GPU rather than on this laptop.

## Project structure

```text
CCITAD/
├── datasets/
│   └── sample_videos/
├── models/
├── outputs/
│   ├── logs/
│   └── videos/
├── src/
│   ├── __init__.py
│   └── main.py
├── .gitignore
├── requirements.txt
└── README.md
```

## 1. Requirements

- Python 3.10 or 3.11 recommended
- Windows 10/11
- Internet connection for first-time dependency and model-weight downloads

## 2. Clone the repository

```powershell
git clone https://github.com/Manieesh/crimevision-ai.git
cd crimevision-ai
```

## 3. Create and activate a virtual environment

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation for this terminal session:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 4. Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

The requirements install Ultralytics, OpenCV, NumPy and PyTorch. The first YOLO run downloads the pretrained `yolov8n.pt` weights automatically.

Check the runtime:

```powershell
python -c "import torch; print('PyTorch:', torch.__version__); print('CUDA available:', torch.cuda.is_available())"
```

CUDA being unavailable is expected on the current Intel Iris Xe setup. CPU execution is supported.

## 5. Add a test video

Place a video you are permitted to use at:

```text
datasets/sample_videos/surveillance.mp4
```

Do not commit private CCTV footage, personally identifiable footage, or large dataset files to this repository. The dataset folders are placeholders only.

## 6. Run the prototype

From the repository root:

```powershell
python -m src.main --source datasets/sample_videos/surveillance.mp4
```

Optional arguments:

```powershell
python -m src.main --help
```

Press **Q** in the preview window to stop processing.

## 7. Outputs

- Annotated video: `outputs/videos/ccitad_output.mp4`
- Detection records: `outputs/logs/detections.csv`

The CSV records frame number, timestamp, tracker ID (when available), class, confidence, bounding box and center coordinates.

## Research roadmap

1. Detection and tracking baseline (current)
2. Human-object interaction representation
3. Scene/context representation
4. Interaction-conditioned temporal modelling
5. Open-set anomaly scoring
6. Uncertainty estimation and controlled evaluation

## Research integrity

- Keep training, validation and test videos separated by source video.
- For open-set experiments, hold out complete anomaly categories from training.
- Report baselines, ablations, false alarms and cross-dataset results.
- Do not describe a detected object or proximity event as a confirmed threat.
- Do not claim novelty or performance improvements until supported by experiments.

## License and datasets

Dataset licenses and usage terms remain with their respective owners. Review each dataset's official terms before downloading or redistributing it.


## Improved human-object association baseline

The interaction module now uses normalized bounding-box edge distance instead of centre distance, filters to portable-object classes by default, assigns each object to at most one nearest person, rejects ambiguous matches, and requires consecutive observations before emitting a candidate. Vehicles are intentionally excluded from person-object association because simple image proximity to a vehicle is not evidence of interaction.

Run the interaction demo:

```powershell
git pull origin main
python -m src.interaction_demo --source datasets/sample_videos/surveillance.mp4
```

Run regression tests:

```powershell
python -m unittest discover -s tests -v
```

These outputs remain spatial interaction candidates, not ownership, intent, or anomaly predictions. Evaluate against manually annotated video before making accuracy claims.


## Web dashboard (React + FastAPI)

The repository now includes a local browser dashboard. It uploads a video to the local FastAPI service, launches the existing YOLOv8n + ByteTrack + interaction pipeline, displays the annotated result, and provides the interaction CSV.

### Start the backend API

From the repository root, activate the Python virtual environment and install the updated dependencies:

```powershell
pip install -r requirements.txt
uvicorn src.api:app --host 127.0.0.1 --port 8000
```

Keep this terminal open. The API health check is available at `http://127.0.0.1:8000/api/health`.

### Start the React frontend

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://127.0.0.1:5173` in your browser.

The dashboard currently supports local video upload (maximum 500 MB), queued/running/completed job status, annotated video playback, and interaction CSV download. The API and dashboard are intended for local research use; do not expose the unauthenticated API to the public internet. Analysis jobs are held in memory and reset when the API process restarts.

The displayed interaction candidates are heuristic spatial associations, not verified ownership, intent, or anomaly classifications.
