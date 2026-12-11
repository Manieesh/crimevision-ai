"""Unit tests for conservative human-object association."""
import unittest

from backend.interaction import InteractionAnalyzer


def det(track_id, class_id, box):
    return {"track_id": track_id, "class_id": class_id, "xyxy": box}


class InteractionAnalyzerTests(unittest.TestCase):
    def test_far_object_is_rejected(self):
        analyzer = InteractionAnalyzer()
        detections = [
            det(1, 0, (100, 100, 160, 260)),
            det(2, 26, (350, 100, 390, 150)),
        ]
        for frame in range(1, 8):
            result = analyzer.update(detections, frame)
        self.assertEqual(result, [])

    def test_close_persistent_object_is_detected(self):
        analyzer = InteractionAnalyzer()
        detections = [
            det(1, 0, (100, 100, 180, 300)),
            det(2, 26, (178, 190, 215, 235)),
        ]
        result = []
        for frame in range(1, 5):
            result = analyzer.update(detections, frame)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["person_track_id"], 1)
        self.assertEqual(result[0]["object_track_id"], 2)
        self.assertGreaterEqual(result[0]["consecutive_hits"], 3)

    def test_vehicle_is_not_treated_as_portable_interaction(self):
        analyzer = InteractionAnalyzer()
        detections = [
            det(1, 0, (100, 100, 180, 300)),
            det(2, 2, (170, 100, 420, 300)),
        ]
        for frame in range(1, 6):
            result = analyzer.update(detections, frame)
        self.assertEqual(result, [])

    def test_ambiguous_two_people_are_rejected(self):
        analyzer = InteractionAnalyzer(ambiguity_margin=0.10)
        detections = [
            det(1, 0, (100, 100, 180, 300)),
            det(3, 0, (210, 100, 290, 300)),
            det(2, 26, (180, 190, 210, 230)),
        ]
        for frame in range(1, 6):
            result = analyzer.update(detections, frame)
        self.assertEqual(result, [])

    def test_missing_track_id_is_ignored(self):
        analyzer = InteractionAnalyzer()
        detections = [
            det(None, 0, (100, 100, 180, 300)),
            det(2, 26, (178, 190, 215, 235)),
        ]
        self.assertEqual(analyzer.update(detections, 1), [])


if __name__ == "__main__":
    unittest.main()
