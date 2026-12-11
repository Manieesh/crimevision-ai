"""Geometry- and persistence-based human-object interaction candidates.

This module reports candidate associations, not ownership or intent.
"""
from __future__ import annotations

from collections import defaultdict, deque
from math import exp, hypot
from typing import Any


class InteractionAnalyzer:
    """Estimate persistent person-object spatial interaction candidates."""

    def __init__(self, history_size: int = 12, threshold: float = 0.48) -> None:
        if history_size < 1:
            raise ValueError("history_size must be at least 1")
        if not 0.0 <= threshold <= 1.0:
            raise ValueError("threshold must be between 0 and 1")
        self.history_size = history_size
        self.threshold = threshold
        self._history: dict[tuple[int, int], deque[int]] = defaultdict(
            lambda: deque(maxlen=self.history_size)
        )

    @staticmethod
    def _iou(a: tuple[float, float, float, float],
             b: tuple[float, float, float, float]) -> float:
        ax1, ay1, ax2, ay2 = a
        bx1, by1, bx2, by2 = b
        ix1, iy1 = max(ax1, bx1), max(ay1, by1)
        ix2, iy2 = min(ax2, bx2), min(ay2, by2)
        intersection = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
        area_a = max(0.0, ax2 - ax1) * max(0.0, ay2 - ay1)
        area_b = max(0.0, bx2 - bx1) * max(0.0, by2 - by1)
        union = area_a + area_b - intersection
        return intersection / union if union > 0 else 0.0

    def update(self, detections: list[dict[str, Any]], frame_number: int
               ) -> list[dict[str, Any]]:
        """Return candidate pairs. Each detection has track_id, class_id, xyxy."""
        people = [d for d in detections
                  if d.get("track_id") is not None and d.get("class_id") == 0]
        objects = [d for d in detections
                   if d.get("track_id") is not None and d.get("class_id") != 0]
        candidates: list[dict[str, Any]] = []
        active_pairs: set[tuple[int, int]] = set()

        for person in people:
            px1, py1, px2, py2 = map(float, person["xyxy"])
            pcx, pcy = (px1 + px2) / 2.0, (py1 + py2) / 2.0
            person_diag = max(hypot(px2 - px1, py2 - py1), 1.0)
            for obj in objects:
                person_id, object_id = int(person["track_id"]), int(obj["track_id"])
                ox1, oy1, ox2, oy2 = map(float, obj["xyxy"])
                ocx, ocy = (ox1 + ox2) / 2.0, (oy1 + oy2) / 2.0
                distance = hypot(pcx - ocx, pcy - ocy) / person_diag
                proximity = exp(-distance / 1.25)
                overlap = self._iou((px1, py1, px2, py2), (ox1, oy1, ox2, oy2))
                spatial = 0.70 * proximity + 0.30 * overlap
                pair = (person_id, object_id)
                active_pairs.add(pair)
                self._history[pair].append(frame_number)
                persistence = len(self._history[pair]) / self.history_size
                score = 0.75 * spatial + 0.25 * persistence
                if score >= self.threshold:
                    candidates.append({
                        "frame_number": frame_number,
                        "person_track_id": person_id,
                        "object_track_id": object_id,
                        "object_class_id": int(obj["class_id"]),
                        "normalized_distance": round(distance, 4),
                        "overlap_iou": round(overlap, 4),
                        "spatial_score": round(spatial, 4),
                        "persistence": round(persistence, 4),
                        "interaction_score": round(score, 4),
                    })

        stale = [pair for pair, frames in self._history.items()
                 if pair not in active_pairs and
                 (not frames or frame_number - frames[-1] > self.history_size * 3)]
        for pair in stale:
            del self._history[pair]
        return candidates
