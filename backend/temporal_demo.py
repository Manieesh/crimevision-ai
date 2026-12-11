"""Run CCITAD temporal feature extraction on a surveillance video.

Example:
    python -m backend.temporal_demo --source datasets/sample_videos/surveillance.mp4
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import cv2
from ultralytics import YOLO

from backend.interaction import InteractionAnalyzer
from backend.temporal import TemporalBehaviourAnalyzer

ROOT = Path(__file__).resolve().parents[1]
TARGET_CLASSES = [0, 1, 2, 3, 5, 7, 24, 25, 26, 28, 32]
CLASS_NAMES = {
    0: "Person", 1: "Bicycle", 2: "Car", 3: "Motorcycle", 5: "Bus",
    7: "Truck", 24: "Backpack", 25: "Umbrella", 26: "Handbag",
    28: "Suitcase", 32: "Sports ball",
}
FIELDS = [
    "track_id", "frame_number", "observations", "short_speed_px_s",
    "long_speed_px_s", "short_normalized_displacement",
    "long_normalized_displacement", "short_path_efficiency",
    "long_path_efficiency", "short_mean_turn_radians",
    "short_stationary_fraction", "mean_interaction_score",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="CCITAD temporal feature demo")
    parser.add_argument("--source", type=Path,
                        default=ROOT / "datasets/sample_videos/surveillance.mp4")
    parser.add_argument("--confidence", type=float, default=0.30)
    parser.add_argument("--imgsz", type=int, default=416)
    parser.add_argument("--no-preview", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    source = args.source.expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(f"Video not found: {source}")

    output_video = ROOT / "outputs/videos/ccitad_temporal_output.mp4"
    output_csv = ROOT / "outputs/logs/temporal_features.csv"
    output_video.parent.mkdir(parents=True, exist_ok=True)
    output_csv.parent.mkdir(parents=True, exist_ok=True)

    capture = cv2.VideoCapture(str(source))
    if not capture.isOpened():
        raise RuntimeError(f"Could not open video: {source}")
    fps = capture.get(cv2.CAP_PROP_FPS) or 25.0
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    writer = cv2.VideoWriter(
        str(output_video), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height)
    )
    if not writer.isOpened():
        capture.release()
        raise RuntimeError(f"Could not create output video: {output_video}")

    model = YOLO("yolov8n.pt")
    interaction_analyzer = InteractionAnalyzer(history_size=12, threshold=0.48)
    temporal_analyzer = TemporalBehaviourAnalyzer(short_window=8, long_window=30)
    frame_number = 0
    try:
        with output_csv.open("w", newline="", encoding="utf-8") as file:
            log = csv.DictWriter(file, fieldnames=FIELDS)
            log.writeheader()
            while True:
                ok, frame = capture.read()
                if not ok:
                    break
                frame_number += 1
                result = model.track(
                    frame, persist=True, tracker="bytetrack.yaml",
                    conf=args.confidence, imgsz=args.imgsz, device="cpu",
                    classes=TARGET_CLASSES, verbose=False,
                )[0]
                detections = []
                if result.boxes is not None and len(result.boxes):
                    coords = result.boxes.xyxy.cpu().numpy()
                    class_ids = result.boxes.cls.int().cpu().tolist()
                    scores = result.boxes.conf.cpu().numpy()
                    ids = (result.boxes.id.int().cpu().tolist()
                           if result.boxes.id is not None else [None] * len(coords))
                    for box, class_id, score, track_id in zip(coords, class_ids, scores, ids):
                        x1, y1, x2, y2 = map(int, box)
                        name = CLASS_NAMES.get(class_id, str(class_id))
                        color = (0, 220, 0) if class_id == 0 else (255, 170, 0)
                        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                        cv2.putText(
                            frame, f"{name} ID:{track_id} {score:.2f}",
                            (x1, max(18, y1 - 6)), cv2.FONT_HERSHEY_SIMPLEX,
                            0.45, color, 1, cv2.LINE_AA,
                        )
                        detections.append({
                            "track_id": track_id, "class_id": class_id,
                            "xyxy": (x1, y1, x2, y2),
                        })

                candidates = interaction_analyzer.update(detections, frame_number)
                interaction_by_person: dict[int, list[float]] = {}
                for candidate in candidates:
                    interaction_by_person.setdefault(
                        candidate["person_track_id"], []
                    ).append(candidate["interaction_score"])

                for detection in detections:
                    if detection["class_id"] != 0 or detection["track_id"] is None:
                        continue
                    x1, y1, x2, y2 = detection["xyxy"]
                    center = ((x1 + x2) / 2.0, (y1 + y2) / 2.0)
                    scores_for_person = interaction_by_person.get(
                        int(detection["track_id"]), []
                    )
                    interaction_score = (
                        sum(scores_for_person) / len(scores_for_person)
                        if scores_for_person else 0.0
                    )
                    features = temporal_analyzer.update(
                        track_id=int(detection["track_id"]),
                        center=center,
                        frame_number=frame_number,
                        fps=fps,
                        person_height=y2 - y1,
                        interaction_score=interaction_score,
                    )
                    log.writerow(features)
                    cv2.putText(
                        frame,
                        f"Temporal: v={features['short_speed_px_s']:.1f}px/s "
                        f"turn={features['short_mean_turn_radians']:.2f}",
                        (x1, min(height - 8, y2 + 18)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 0), 1, cv2.LINE_AA,
                    )

                cv2.putText(
                    frame, f"CCITAD temporal features | Frame {frame_number}",
                    (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                    (0, 255, 255), 2, cv2.LINE_AA,
                )
                writer.write(frame)
                if not args.no_preview:
                    shown = frame
                    if width > 960:
                        shown = cv2.resize(frame, (960, int(height * 960 / width)))
                    cv2.imshow("CCITAD v0.3 - Temporal features", shown)
                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        break
    finally:
        capture.release()
        writer.release()
        cv2.destroyAllWindows()

    print("Temporal feature extraction complete.")
    print(f"Annotated video: {output_video}")
    print(f"Temporal feature log: {output_csv}")
    print("These features are descriptors, not anomaly predictions.")


if __name__ == "__main__":
    main()
