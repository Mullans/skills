"""Regression checks for benchmark accounting and score eligibility."""
import unittest

from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/session-learning"))
from retrieval_method_comparison import (
    bm25_scores, candidate_for, fixture, qualifying_score, recall_counts, replay, seed,
)


class RetrievalComparisonTests(unittest.TestCase):
    def test_partial_match_counts_a_miss_and_an_extraneous_lesson(self):
        self.assertEqual(recall_counts({"a", "b"}, {"a", "c"}), (1, 1, 1))

    def test_bm25_prefers_relevant_field_and_abstains_on_no_overlap(self):
        documents = [[("secret redaction", 2), ("sanitize", 1)],
                     [("dashboard color", 2), ("redaction", 1)]]
        scores = bm25_scores("redaction", documents)
        self.assertGreater(scores[0], scores[1])
        self.assertEqual(bm25_scores("migration", documents), [0, 0])

    def test_fallback_cannot_displace_a_direct_match(self):
        self.assertEqual(qualifying_score(51, 1, .8), 51)
        self.assertEqual(qualifying_score(0, .79, .8), 0)
        self.assertEqual(qualifying_score(0, .8, .8), 25)

    def test_project_lesson_is_invisible_in_another_project(self):
        records, events = fixture()
        event = next(event for event in events if event[1] == "other-project")
        with TemporaryDirectory() as directory:
            roots, home, data = seed(Path(directory), records)
            for project, expected in (("atlas", ["snapshot"]), ("birch", [])):
                with self.subTest(project=project):
                    candidate = candidate_for("bm25", records, project, None)
                    row = replay(candidate, roots[project], home, data, event, project)
                    self.assertEqual(set(row["emitted"]) & {"snapshot"}, set(expected))
