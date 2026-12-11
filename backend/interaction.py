"""Conservative, geometry-based human-object interaction candidates.

The analyzer intentionally favours precision over recall:
* only portable/handheld COCO classes are considered by default;
* distance is measured between box edges, not box centres;
* each object can be assigned to at most one person in a frame;
* ambiguous nearest-person matches are rejected;
* a pair must persist for multiple consecutive frames.

These are candidate spatial associations, not proof of ownership, intent, or
anomalous behaviour. Pixel geometry is camera-dependent and must be evaluated
against annotated data before research claims are made.
"""
from __future__ import annotations

from collections import defaultdict, deque
from math import exp, hypot
from typing import Any


DEFAULT_INTERACTION_CLASSES = {1, 24, 25, 26, 28, 32}


class InteractionAnalyzer:
    """Estimate conservative, persistent person-portable-object associations."""

    def __init__(
        self,
        history_size: int = 12,
        threshold: float = 0.48,
        min_consecutive_hits: int = 3,
        max_normalized_gap: float = 0.42,
        ambiguity_margin: float = 0.10,
        interaction_classes: set[int] | None = None,
    ) -> None:
        if history_size < 1:
            raise ValueError("history_size must be at least 1")
        if not 0.0 <= threshold <= 1.0:
            raise ValueError("threshold must be between 0 and 1")
        if min_consecutive_hits < 1 or min_consecutive_hits > history_size:
            raise ValueError("min_consecutive_hits must be within history_size")
        if max_normalized_gap <= 0:
            raise ValueError("max_normalized_gap must be positive")
        if ambiguity_margin < 0:
            raise ValueError("ambiguity_margin cannot be negative")

        self.history_size = history_size
        self.threshold = threshold
        self.min_consecutive_hits = min_consecutive_hits
        self.max_normalized_gap = max_normalized_gap
        self.ambiguity_margin = ambiguity_margin
        self.interaction_classes = (
            set(interaction_classes)
            if interaction_classes is not None
            else set(DEFAULT_INTERACTION_CLASSES)
        )
        self._history: dict[tuple[int, int], deque[int]] = defaultdict(
            lambda: deque(maxlen=self.history_size)
        )

    @staticmethod
    def _box(box: Any) -> tuple[float, float, float, float]:
        if len(box) != 4:
            raise ValueError("Each xyxy box must contain exactly four values")
        x1, y1, x2, y2 = map(float, box)
        if x2 <= x1 or y2 <= y1:
            raise ValueError("Bounding boxes must have positive width and height")
        return x1, y1, x2, y2

    @staticmethod
    def _overlap_ratio(
        person: tuple[float, float, float, float],
        obj: tuple[float, float, float, float],
    ) -> float:
        """Intersection divided by the smaller box area (containment-aware)."""
        px1, py1, px2, py2 = person
        ox1, oy1, ox2, oy2 = obj
        ix1, iy1 = max(px1, ox1), max(py1, oy1)
        ix2, iy2 = min(px2, ox2), min(py2, oy2)
        intersection = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
        person_area = (px2 - px1) * (py2 - py1)
        object_area = (ox2 - ox1) * (oy2 - oy1)
        denominator = min(person_area, object_area)
        return intersection / denominator if denominator > 0 else 0.0

    @staticmethod
    def _edge_gap(
        a: tuple[float, float, float, float],
        b: tuple[float, float, float, float],
    ) -> float:
        """Euclidean distance between rectangle edges; zero when overlapping."""
        ax1, ay1, ax2, ay2 = a
        bx1, by1, bx2, by2 = b
        dx = max(ax1 - bx2, bx1 - ax2, 0.0)
        dy = max(ay1 - by2, by1 - ay2, 0.0)
        return hypot(dx, dy)

    def update(
        self, detections: list[dict[str, Any]], frame_number: int
    ) -> list[dict[str, Any]]:
        """Return one-to-one, temporally persistent candidate associations.

        Detection dictionaries require track_id, class_id, and xyxy. Untracked
        detections and non-portable classes are ignored.
        """
        people = []
        objects = []
        for detection in detections:
            if detection.get("track_id") is None:
                continue
            class_id = int(detection["class_id"])
            if class_id == 0:
                people.append(detection)
            elif class_id in self.interaction_classes:
                objects.append(detection)

        # Build gated candidate pairs per object. Vehicle detections are
        # intentionally excluded: proximity to a car is scene context, not
        # evidence that the person is interacting with/carrying that vehicle.
        ranked_by_object: dict[int, list[dict[str, Any]]] = defaultdict(list)
        for obj in objects:
            object_id = int(obj["track_id"])
            object_box = self._box(obj["xyxy"])
            class_id = int(obj["class_id"])
            class_gap_limit = (
                min(self.max_normalized_gap, 0.30)
                if class_id == 1
                else self.max_normalized_gap
            )
            for person in people:
                person_id = int(person["track_id"])
                if person_id == object_id:
                    continue
                person_box = self._box(person["xyxy"])
                person_height = max(person_box[3] - person_box[1], 1.0)
                gap = self._edge_gap(person_box, object_box)
                normalized_gap = gap / person_height
                if normalized_gap > class_gap_limit:
                    continue

                overlap = self._overlap_ratio(person_box, object_box)
                proximity = exp(-normalized_gap / 0.35)
                spatial_score = 0.75 * proximity + 0.25 * overlap
                # Lower rank is better. Overlap helps break close-distance ties.
                rank = normalized_gap - 0.12 * overlap
                ranked_by_object[object_id].append({
                    "person_id": person_id,
                    "object_id": object_id,
                    "object_class_id": class_id,
                    "normalized_gap": normalized_gap,
                    "overlap_ratio": overlap,
                    "spatial_score": spatial_score,
                    "rank": rank,
                })

        # Assign an object only to its unambiguous nearest person.
        selected: list[dict[str, Any]] = []
        for object_id, ranked in ranked_by_object.items():
            ranked.sort(key=lambda item: item["rank"])
            if len(ranked) > 1:
                margin = ranked[1]["rank"] - ranked[0]["rank"]
                if margin < self.ambiguity_margin:
                    # In a crowded/ambiguous scene, emit no association.
                    continue
            selected.append(ranked[0])

        active_pairs: set[tuple[int, int]] = set()
        candidates: list[dict[str, Any]] = []
        for item in selected:
            person_id = item["person_id"]
            object_id = item["object_id"]
            pair = (person_id, object_id)
            active_pairs.add(pair)
            history = self._history[pair]

            # Do not let intermittent reappearances accumulate as persistence.
            if history and frame_number - history[-1] > 1:
                history.clear()
            if not history or history[-1] != frame_number:
                history.append(frame_number)

            consecutive_hits = len(history)
            persistence = min(consecutive_hits / self.history_size, 1.0)
            score = 0.80 * item["spatial_score"] + 0.20 * persistence

            if (
                consecutive_hits >= self.min_consecutive_hits
                and score >= self.threshold
            ):
                candidates.append({
                    "frame_number": int(frame_number),
                    "person_track_id": person_id,
                    "object_track_id": object_id,
                    "object_class_id": item["object_class_id"],
                    # Keep the old field for compatibility; it now means
                    # normalized rectangle-edge gap, not centre distance.
                    "normalized_distance": round(item["normalized_gap"], 4),
                    "overlap_ratio": round(item["overlap_ratio"], 4),
                    "spatial_score": round(item["spatial_score"], 4),
                    "persistence": round(persistence, 4),
                    "interaction_score": round(score, 4),
                    "consecutive_hits": consecutive_hits,
                })

        # Remove histories for pairs that have not been selected recently.
        stale = [
            pair for pair, history in self._history.items()
            if pair not in active_pairs
            and (not history or frame_number - history[-1] > self.history_size * 2)
        ]
        for pair in stale:
            del self._history[pair]

        return candidates
