from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/session-learning"))
from retrieval_fusion import dense_ranks, fuse, summarize
from retrieval_method_comparison import engine


class FusionTests(unittest.TestCase):
    def test_ties_share_rank_and_zero_scores_do_not_contribute(self):
        self.assertEqual(dense_ranks({"a": 3, "b": 3, "c": 2, "d": 0}), {"a": 1, "b": 1, "c": 2})

    def test_evidence_can_promote_an_existing_candidate(self):
        ranks = [{"a": 4, "b": 2, "c": 1}, {"c": 7}, {}]
        self.assertEqual(fuse(["a", "b", "c"], ranks, (1, 2, 0), 10)[0], "c")

    def test_compound_score_requires_all_applicable_lessons(self):
        row = {"expected": ["a", "b"], "emitted": ["a"], "critical_expected": ["a"],
               "critical_delivered": 1, "critical_top8": 1, "top8": 1,
               "target_extraneous": 0, "unjudged_tokens": 0, "irrelevant_tokens": 0,
               "total_tokens": 10}
        self.assertEqual(summarize([row])["compound_complete"], 0)

    def test_three_applicable_lessons_can_fit_in_one_hook_response(self):
        lessons = [{"id": f"lesson.fixture.{idx}", "authority": authority, "statement": "Verified rule.",
                    "safe_path": ["check evidence"], "exceptions": []}
                   for idx, authority in enumerate(("project", "local", "project", "local"))]
        result = engine._hook_context("PreToolUse", lessons, engine.DEFAULT_CONFIG["max_context_characters"],
                                      engine.DEFAULT_CONFIG["max_lessons_per_event"])
        self.assertEqual(len(result["_emitted"]), 3)
        self.assertEqual(result["_emitted"][:2], ["project:lesson.fixture.0", "local:lesson.fixture.1"])
