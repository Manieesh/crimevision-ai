"""Multi-timescale temporal behaviour features for tracked people.

This is a feature-extraction baseline, not a trained anomaly classifier.
It computes interpretable motion and interaction-history descriptors at
short and longer windows. Pixel-based speed is camera-dependent; normalized
displacement is included to make cross-video comparisons more meaningful.
"""
from __future__ import annotations

from collections import defaultdict, deque
from math import atan2, hypot, pi
from typing import Any


class TemporalBehaviourAnalyzer:
    """Extract short/long-window motion features for each person track."""

    def __init__(self, short_window: int = 8, long_window: int = 30) -> None:
        if short_window < 2 or long_window <= short_window:
            raise ValueError("Require 2 <= short_window < long_window")
        self.short_window = short_window
        self.long_window = long_window
        self._tracks: dict[int, deque[dict[str, Any]]] = defaultdict(
            lambda: deque(maxlen=self.long_window + 1)
        )

    @staticmethod
    def _angle_change(points: list[tuple[float, float]]) -> float:
        """Mean absolute heading change in radians, ignoring tiny movements."""
        headings: list[float] = []
        for first, second in zip(points, points[1:]):
            dx, dy = second[0] - first[0], second[1] - first[1]
            if hypot(dx, dy) > 1.0:
                headings.append(atan2(dy, dx))
        if len(headings) < 2:
            return 0.0
        changes = []
        for a, b in zip(headings, headings[1:]):
            delta = (b - a + pi) % (2 * pi) - pi
            changes.append(abs(delta))
        return sum(changes) / len(changes)

    def update(
        self,
        track_id: int,
        center: tuple[float, float],
        frame_number: int,
        fps: float,
        person_height: float,
        interaction_score: float = 0.0,
    ) -> dict[str, float | int]:
        """Append one observation and return temporal descriptors."""
        if fps <= 0:
            raise ValueError("fps must be positive")
        history = self._tracks[int(track_id)]
        history.append({
            "frame": int(frame_number),
            "center": (float(center[0]), float(center[1])),
            "height": max(float(person_height), 1.0),
            "interaction": min(max(float(interaction_score), 0.0), 1.0),
        })
        records = list(history)
        short_records = records[-(self.short_window + 1):]

        def motion_stats(window: list[dict[str, Any]]) -> tuple[float, float, float]:
            if len(window) < 2:
                return 0.0, 0.0, 0.0
            first = window[0]
            last = window[-1]
            elapsed = max((last["frame"] - first["frame"]) / fps, 1.0 / fps)
            path = sum(
                hypot(b["center"][0] - a["center"][0],
                      b["center"][1] - a["center"][1])
                for a, b in zip(window, window[1:])
            )
            displacement = hypot(
                last["center"][0] - first["center"][0],
                last["center"][1] - first["center"][1],
            )
            mean_height = sum(item["height"] for item in window) / len(window)
            return path / elapsed, displacement / max(mean_height, 1.0), (
                displacement / path if path > 0 else 0.0
            )

        short_speed, short_norm_disp, short_efficiency = motion_stats(short_records)
        long_speed, long_norm_disp, long_efficiency = motion_stats(records)
        points = [item["center"] for item in short_records]
        turn_rate = self._angle_change(points)
        interaction_values = [item["interaction"] for item in records]
        interaction_mean = (
            sum(interaction_values) / len(interaction_values)
            if interaction_values else 0.0
        )
        stationary_fraction = 0.0
        if len(short_records) > 1:
            still = 0
            for a, b in zip(short_records, short_records[1:]):
                distance = hypot(
                    b["center"][0] - a["center"][0],
                    b["center"][1] - a["center"][1],
                )
                if distance / max(a["height"], 1.0) < 0.015:
                    still += 1
            stationary_fraction = still / (len(short_records) - 1)

        return {
            "track_id": int(track_id),
            "frame_number": int(frame_number),
            "observations": len(records),
            "short_speed_px_s": round(short_speed, 4),
            "long_speed_px_s": round(long_speed, 4),
            "short_normalized_displacement": round(short_norm_disp, 4),
            "long_normalized_displacement": round(long_norm_disp, 4),
            "short_path_efficiency": round(short_efficiency, 4),
            "long_path_efficiency": round(long_efficiency, 4),
            "short_mean_turn_radians": round(turn_rate, 4),
            "short_stationary_fraction": round(stationary_fraction, 4),
            "mean_interaction_score": round(interaction_mean, 4),
        }
