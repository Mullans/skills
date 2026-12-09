from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/session-learning"))
from retrieval_impact import summarize_impact


class RetrievalImpactTests(unittest.TestCase):
    def test_critical_misses_and_repeated_misses_use_distinct_event_ids(self):
        labels = {"critical": [4, "At least one lost row"], "minor": [1, "Wrong highlight"]}
        rows = [
            {"id": "first", "expected": ["critical", "minor"], "emitted": ["minor"]},
            {"id": "second", "expected": ["critical"], "emitted": []},
            {"id": "third", "expected": ["critical"], "emitted": ["critical"]},
        ]
        result = summarize_impact(rows, labels)
        self.assertEqual(result["weighted"], {"possible": 13, "recalled": 5, "missed": 8})
        self.assertEqual(result["by_impact"][4], {"possible": 3, "correct": 1, "missed": 2})
        self.assertEqual(result["repeated"]["critical"]["miss_events"], ["first", "second"])
        self.assertNotIn("minor", result["repeated"])

    def test_duplicate_event_id_cannot_inflate_repeated_misses(self):
        row = {"id": "first", "expected": ["critical"], "emitted": []}
        with self.assertRaises(ValueError):
            summarize_impact([row, row], {"critical": [4, "At least one lost row"]})
