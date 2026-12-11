# CCITAD — Context-Aware Intelligent Surveillance

Research prototype for **Context-Aware Human-Object Interaction and Temporal Feature Fusion for Open-Set Anomaly Detection in Surveillance Videos**.

Author: Manieesh Kumar R  
Register Number: URK24CS9002

## Clean project structure

```text
crimevision-ai/
├── backend/                 # Python + FastAPI + computer vision
│   ├── api.py               # REST API for the website
│   ├── main.py              # YOLO detection + ByteTrack
│   ├── interaction.py       # Human-object candidate analysis
│   ├── interaction_demo.py  # Interaction video pipeline
│   ├── temporal.py          # Temporal feature extraction
│   ├── temporal_demo.py     # Temporal video pipeline
│   ├── requirements.txt     # Python dependencies
│   └── tests/
├── frontend/                # React + Vite website
│   ├── src/
│   ├── index.html
│   └── package.json
├── datasets/                # Input videos (keep private/local)
├── outputs/                 # Generated videos and CSV files
├── .gitignore
└── README.md
```

**Rule:** Frontend code goes only in frontend/. Python/backend code goes only in backend/.

## 1. Requirements

- Windows 10/11
- Python 3.10 or 3.11
- Node.js and npm
- VS Code

The current prototype is configured for CPU inference and a low-memory laptop.

## 2. Get the project

```powershell
git clone https://github.com/Manieesh/crimevision-ai.git
cd crimevision-ai
```

If you already have the project locally:

```powershell
git pull origin main
```

## 3. Install and start the backend

Open Terminal 1 at the repository root:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r backend/requirements.txt
uvicorn backend.api:app --host 127.0.0.1 --port 8000
```

Keep this terminal running. Check the API at http://127.0.0.1:8000/api/health.

## 4. Install and start the frontend

Open Terminal 2 at the repository root:

```powershell
cd frontend
npm install
npm run dev
```

Open the website: http://127.0.0.1:5173

## 5. Run Python modules manually (optional)

Run these commands from the repository root with the backend virtual environment active.

Detection and tracking:

```powershell
python -m backend.main --source datasets/sample_videos/surveillance.mp4
```

Human-object interaction candidates:

```powershell
python -m backend.interaction_demo --source datasets/sample_videos/surveillance.mp4
```

Temporal feature extraction:

```powershell
python -m backend.temporal_demo --source datasets/sample_videos/surveillance.mp4
```

Run interaction tests:

```powershell
python -m unittest discover -s backend/tests -v
```

## 6. Outputs

- Detection video: outputs/videos/ccitad_output.mp4
- Interaction video: outputs/videos/ccitad_hoi_output.mp4
- Temporal video: outputs/videos/ccitad_temporal_output.mp4
- Detection CSV: outputs/logs/detections.csv
- Interaction CSV: outputs/logs/interactions.csv
- Temporal CSV: outputs/logs/temporal_features.csv

## Research limitations

Interaction outputs are heuristic spatial candidates, not verified ownership or intent. Temporal values are descriptors, not anomaly predictions. Open-set anomaly scoring is not yet implemented. Evaluate with annotated datasets before making performance or novelty claims.

Do not commit private CCTV footage or other personally identifiable video to this repository. Do not expose the unauthenticated local API to the public internet.


## Frontend component structure

The React interface is split into reusable components, pages and API services:

```text
frontend/src/
├── components/
│   ├── Header.jsx
│   ├── MetricCard.jsx
│   ├── PipelineStatus.jsx
│   └── Sidebar.jsx
├── pages/
│   ├── Dashboard.jsx
│   ├── VideoAnalysis.jsx
│   ├── InteractionAnalysis.jsx
│   └── TemporalAnalysis.jsx
├── services/
│   └── api.js
├── App.jsx
├── main.jsx
└── styles.css
```

Navigation is handled inside the React app. The dashboard and video-analysis page are connected to the FastAPI service. Interaction and temporal pages currently explain the implemented feature extractors and their limitations; they do not yet show per-frame charts or claim anomaly classification.

After pulling frontend updates, run `cd frontend`, `npm install` (only if dependencies changed), then `npm run dev`. For a production compile check, run `npm run build` from the frontend directory.
