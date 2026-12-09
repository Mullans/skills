from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/session-learning"))
from retrieval_expansion import evidence_fields, select_settings


class ExpansionTests(unittest.TestCase):
    def test_expansion_only_reads_the_lessons_linked_evidence(self):
        lesson = {"provenance": [{"evidence_id": "verified"}]}
        proofs = {"verified": {"attempted_behavior": "A stale callback fired after ARming"},
                  "other": {"attempted_behavior": "Unrelated sentinel text"}}
        terms = evidence_fields(lesson, proofs)
        self.assertTrue(any("callback" in text for text, _ in terms))
        self.assertTrue(all("sentinel" not in text for text, _ in terms))

    def test_threshold_selection_prioritizes_critical_recall(self):
        rows = [
            {"setting": 1, "critical_correct": 2, "correct": 4, "target_extraneous": 0},
            {"setting": 2, "critical_correct": 3, "correct": 4, "target_extraneous": 1},
        ]
        self.assertEqual(select_settings(rows), 2)
