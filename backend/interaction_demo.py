"""Run the CCITAD human-object interaction candidate prototype.

Example:
    python -m backend.interaction_demo --source datasets/sample_videos/surveillance.mp4
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path

import cv2
from ultralytics import YOLO

from backend.interaction import InteractionAnalyzer

ROOT = Path(__file__).resolve().parents[1]
MODEL_NAME = "yolov8n.pt"
TARGET_CLASSES = [0, 1, 2, 3, 5, 7, 24, 25, 26, 28, 32]
CLASS_NAMES = {
    0: "Person", 1: "Bicycle", 2: "Car", 3: "Motorcycle", 5: "Bus",
    7: "Truck", 24: "Backpack", 25: "Umbrella", 26: "Handbag",
    28: "Suitcase", 32: "Sports ball",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="CCITAD human-object interaction demo")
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

    output_video = ROOT / "outputs/videos/ccitad_hoi_output.mp4"
    output_csv = ROOT / "outputs/logs/interactions.csv"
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

    model = YOLO(MODEL_NAME)
    analyzer = InteractionAnalyzer(history_size=12, threshold=0.48)
    fields = [
        "frame_number", "person_track_id", "object_track_id", "object_class_id",
        "normalized_distance", "overlap_ratio", "spatial_score", "persistence",
        "interaction_score", "consecutive_hits",
    ]
    frame_number = 0
    try:
        with output_csv.open("w", newline="", encoding="utf-8") as file:
            log = csv.DictWriter(file, fieldnames=fields)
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

                candidates = analyzer.update(detections, frame_number)
                by_id = {d["track_id"]: d for d in detections if d["track_id"] is not None}
                for candidate in candidates:
                    log.writerow(candidate)
                    person = by_id.get(candidate["person_track_id"])
                    obj = by_id.get(candidate["object_track_id"])
                    if person and obj:
                        p = person["xyxy"]
                        o = obj["xyxy"]
                        pc = (int((p[0] + p[2]) / 2), int((p[1] + p[3]) / 2))
                        oc = (int((o[0] + o[2]) / 2), int((o[1] + o[3]) / 2))
                        cv2.line(frame, pc, oc, (0, 255, 255), 2)
                        cv2.putText(
                            frame, f"HOI candidate {candidate['interaction_score']:.2f}",
                            (oc[0], max(18, oc[1] - 8)), cv2.FONT_HERSHEY_SIMPLEX,
                            0.42, (0, 255, 255), 2, cv2.LINE_AA,
                        )

                cv2.putText(
                    frame, f"CCITAD HOI | Frame {frame_number} | Candidates {len(candidates)}",
                    (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.6,
                    (0, 255, 255), 2, cv2.LINE_AA,
                )
                writer.write(frame)
                if not args.no_preview:
                    shown = frame
                    if width > 960:
                        shown = cv2.resize(frame, (960, int(height * 960 / width)))
                    cv2.imshow("CCITAD v0.2 - HOI candidates", shown)
                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        break
    finally:
        capture.release()
        writer.release()
        cv2.destroyAllWindows()

    print("HOI candidate analysis complete.")
    print(f"Annotated video: {output_video}")
    print(f"Interaction log: {output_csv}")
    print("Reminder: proximity-based candidates are not proof of ownership or intent.")


if __name__ == "__main__":
    main()
