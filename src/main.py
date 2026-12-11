"""
CCITAD v0.1 — Object detection and multi-object tracking.

Research prototype:
Context-Aware Human-Object Interaction and Temporal Feature
Fusion for Open-Set Anomaly Detection in Surveillance Videos.

Author: Manieesh Kumar R
Register Number: URK24CS9002

This baseline detects and tracks selected COCO objects. It does not
yet infer person-object ownership or classify anomalous behaviour.
"""

from __future__ import annotations

import argparse
import csv
import time
from collections import defaultdict, deque
from pathlib import Path

import cv2
from ultralytics import YOLO


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DEFAULT_SOURCE = PROJECT_ROOT / "datasets" / "sample_videos" / "surveillance.mp4"
OUTPUT_VIDEO = PROJECT_ROOT / "outputs" / "videos" / "ccitad_output.mp4"
OUTPUT_CSV = PROJECT_ROOT / "outputs" / "logs" / "detections.csv"

MODEL_NAME = "yolov8n.pt"
IMAGE_SIZE = 416
CONFIDENCE = 0.30
DEVICE = "cpu"
MAX_TRAJECTORY_POINTS = 30

# COCO class IDs: person, bicycle, car, motorcycle, bus, truck,
# backpack, umbrella, handbag, suitcase, sports ball.
TARGET_CLASSES = [0, 1, 2, 3, 5, 7, 24, 25, 26, 28, 32]

CLASS_NAMES = {
    0: "Person",
    1: "Bicycle",
    2: "Car",
    3: "Motorcycle",
    5: "Bus",
    7: "Truck",
    24: "Backpack",
    25: "Umbrella",
    26: "Handbag",
    28: "Suitcase",
    32: "Sports ball",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="CCITAD v0.1: YOLO object detection + ByteTrack."
    )
    parser.add_argument(
        "--source",
        type=Path,
        default=DEFAULT_SOURCE,
        help="Path to an input video file.",
    )
    parser.add_argument(
        "--confidence",
        type=float,
        default=CONFIDENCE,
        help="Minimum detection confidence (0 to 1).",
    )
    parser.add_argument(
        "--imgsz",
        type=int,
        default=IMAGE_SIZE,
        help="YOLO inference image size. Use 320 or 416 on low-memory systems.",
    )
    parser.add_argument(
        "--no-preview",
        action="store_true",
        help="Process the video without opening a preview window.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    source = args.source.expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(
            f"Input video not found: {source}\n"
            "Add a video or pass its path with --source."
        )

    if not 0.0 < args.confidence < 1.0:
        raise ValueError("--confidence must be greater than 0 and less than 1.")

    OUTPUT_VIDEO.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)

    print("=" * 60)
    print("CCITAD — CONTEXT-AWARE INTELLIGENT SURVEILLANCE")
    print("Prototype v0.1: detection and tracking baseline")
    print("=" * 60)
    print(f"Input: {source}")
    print(f"Device: {DEVICE}")
    print(f"Image size: {args.imgsz}")

    print("\nLoading pretrained YOLO model...")
    model = YOLO(MODEL_NAME)
    print("Model ready. The first run may download model weights.")

    capture = cv2.VideoCapture(str(source))
    if not capture.isOpened():
        raise RuntimeError(f"OpenCV could not open video: {source}")

    source_fps = capture.get(cv2.CAP_PROP_FPS)
    if source_fps <= 0:
        source_fps = 25.0

    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))

    if width <= 0 or height <= 0:
        capture.release()
        raise RuntimeError("The input video has invalid frame dimensions.")

    # MP4V is broadly supported by OpenCV on Windows.
    writer = cv2.VideoWriter(
        str(OUTPUT_VIDEO),
        cv2.VideoWriter_fourcc(*"mp4v"),
        source_fps,
        (width, height),
    )
    if not writer.isOpened():
        capture.release()
        raise RuntimeError(f"Could not create output video: {OUTPUT_VIDEO}")

    trajectories: dict[int, deque[tuple[int, int]]] = defaultdict(
        lambda: deque(maxlen=MAX_TRAJECTORY_POINTS)
    )

    frame_number = 0
    processed_frames = 0
    start_time = time.perf_counter()

    csv_fields = [
        "frame_number",
        "timestamp_seconds",
        "track_id",
        "class_id",
        "object_name",
        "confidence",
        "center_x",
        "center_y",
        "x1",
        "y1",
        "x2",
        "y2",
    ]

    try:
        with OUTPUT_CSV.open("w", newline="", encoding="utf-8") as csv_file:
            csv_writer = csv.DictWriter(csv_file, fieldnames=csv_fields)
            csv_writer.writeheader()

            while True:
                success, frame = capture.read()
                if not success:
                    break

                frame_number += 1

                results = model.track(
                    frame,
                    persist=True,
                    tracker="bytetrack.yaml",
                    conf=args.confidence,
                    imgsz=args.imgsz,
                    device=DEVICE,
                    classes=TARGET_CLASSES,
                    verbose=False,
                )

                result = results[0]
                object_count = 0

                if result.boxes is not None and len(result.boxes) > 0:
                    boxes = result.boxes
                    xyxy = boxes.xyxy.cpu().numpy()
                    class_ids = boxes.cls.int().cpu().tolist()
                    confidences = boxes.conf.cpu().numpy()

                    if boxes.id is not None:
                        track_ids = boxes.id.int().cpu().tolist()
                    else:
                        # Detection can still be visualized/logged when the
                        # tracker has not assigned an ID to a box.
                        track_ids = [None] * len(xyxy)

                    for coords, track_id, class_id, score in zip(
                        xyxy, track_ids, class_ids, confidences
                    ):
                        x1, y1, x2, y2 = [int(value) for value in coords]
                        center_x = (x1 + x2) // 2
                        center_y = (y1 + y2) // 2
                        object_name = CLASS_NAMES.get(
                            class_id, f"Class {class_id}"
                        )

                        object_count += 1
                        color = (0, 220, 0) if class_id == 0 else (255, 170, 0)

                        cv2.rectangle(
                            frame, (x1, y1), (x2, y2), color, 2
                        )

                        id_text = (
                            f"ID {track_id}" if track_id is not None else "ID pending"
                        )
                        label = f"{id_text} | {object_name} | {score:.2f}"

                        cv2.putText(
                            frame,
                            label,
                            (x1, max(20, y1 - 8)),
                            cv2.FONT_HERSHEY_SIMPLEX,
                            0.48,
                            color,
                            2,
                            cv2.LINE_AA,
                        )

                        if track_id is not None:
                            trajectories[track_id].append((center_x, center_y))
                            points = list(trajectories[track_id])
                            for index in range(1, len(points)):
                                cv2.line(
                                    frame,
                                    points[index - 1],
                                    points[index],
                                    (255, 0, 255),
                                    2,
                                )

                        csv_writer.writerow(
                            {
                                "frame_number": frame_number,
                                "timestamp_seconds": round(
                                    frame_number / source_fps, 3
                                ),
                                "track_id": (
                                    track_id if track_id is not None else ""
                                ),
                                "class_id": class_id,
                                "object_name": object_name,
                                "confidence": round(float(score), 5),
                                "center_x": center_x,
                                "center_y": center_y,
                                "x1": x1,
                                "y1": y1,
                                "x2": x2,
                                "y2": y2,
                            }
                        )

                processed_frames += 1
                elapsed = time.perf_counter() - start_time
                average_fps = processed_frames / max(elapsed, 1e-9)

                # Compact status panel.
                cv2.rectangle(frame, (10, 10), (350, 100), (25, 25, 25), -1)
                cv2.putText(
                    frame,
                    "CCITAD | DETECTION + TRACKING",
                    (20, 34),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.55,
                    (0, 255, 255),
                    2,
                    cv2.LINE_AA,
                )
                cv2.putText(
                    frame,
                    f"Frame: {frame_number}/{total_frames or '?'}",
                    (20, 58),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.48,
                    (255, 255, 255),
                    1,
                    cv2.LINE_AA,
                )
                cv2.putText(
                    frame,
                    f"Objects: {object_count} | Avg FPS: {average_fps:.2f}",
                    (20, 81),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.48,
                    (255, 255, 255),
                    1,
                    cv2.LINE_AA,
                )

                writer.write(frame)

                if not args.no_preview:
                    preview = frame
                    max_preview_width = 960
                    if width > max_preview_width:
                        scale = max_preview_width / width
                        preview = cv2.resize(
                            frame,
                            (max_preview_width, int(height * scale)),
                        )

                    cv2.imshow("CCITAD v0.1 — Detection and Tracking", preview)
                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        print("\nStopped by user.")
                        break

                if frame_number % 100 == 0:
                    print(
                        f"Processed {frame_number}/{total_frames or '?'} "
                        f"frames | average FPS: {average_fps:.2f}"
                    )

    finally:
        capture.release()
        writer.release()
        cv2.destroyAllWindows()

    total_seconds = time.perf_counter() - start_time
    print("\n" + "=" * 60)
    print("CCITAD v0.1 processing finished")
    print(f"Frames processed: {processed_frames}")
    print(f"Elapsed time: {total_seconds:.2f} seconds")
    print(f"Average processing FPS: {processed_frames / max(total_seconds, 1e-9):.2f}")
    print(f"Annotated video: {OUTPUT_VIDEO}")
    print(f"Detection CSV: {OUTPUT_CSV}")
    print("=" * 60)


if __name__ == "__main__":
    main()
