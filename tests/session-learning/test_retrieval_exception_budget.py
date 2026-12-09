from datetime import date, timedelta
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/session-learning"))
from retrieval_exception_budget import composite_candidates, composite_signature, packaging_budget, reviewed_composite
from retrieval_method_comparison import engine


AS_OF = date(2026, 12, 8)


def decision(session, task, *lessons, days_ago=0):
    return dict(session=session, task_signature=task, date=(AS_OF - timedelta(days=days_ago)).isoformat(),
                applicable=lessons)


class RetrievalExceptionBudgetTests(unittest.TestCase):
    def test_raising_count_and_characters_can_both_be_required(self):
        records = [{"id": f"lesson.test.{i}", "authority": "project",
                    "statement": "x" * 1100, "safe_path": [], "exceptions": []}
                   for i in range(5)]
        self.assertEqual(len(packaging_budget(records, 5, 4000)["_emitted"]), 3)
        self.assertEqual(len(packaging_budget(records, 3, 8000)["_emitted"]), 3)
        self.assertEqual(len(packaging_budget(records, 5, 8000)["_emitted"]), 5)
        self.assertEqual(engine.DEFAULT_CONFIG["max_context_characters"], 4000)

    def test_frequency_counts_sessions_and_task_variety(self):
        repeated = [decision("s1", "same task", "a", "b")] * 10
        separate = [decision(f"s{i}", f"task-{i % 3}", "a", "b") for i in range(2, 6)]
        self.assertEqual(composite_candidates(repeated, AS_OF), [])
        result = composite_candidates(repeated + separate, AS_OF)
        self.assertEqual(result[0]["support_sessions"], 5)
        self.assertEqual(result[0]["members"], ["a", "b"])

    def test_unilateral_or_expired_overlap_does_not_qualify(self):
        shared = [decision(f"s{i}", f"task-{i}", "a", "b") for i in range(5)]
        alone = [decision(f"solo{i}", "other", "a") for i in range(3)]
        expired = [decision(f"old{i}", "other", "a", "b", days_ago=31) for i in range(5)]
        self.assertEqual(composite_candidates(shared + alone + expired, AS_OF), [])

    def test_different_decisions_in_one_session_do_not_invent_co_applicability(self):
        separate = [
            decision(f"s{i}", f"task-{i}", lesson)
            for i in range(5) for lesson in ("a", "b")
        ]
        self.assertEqual(composite_candidates(separate, AS_OF), [])

    def test_reviewed_composite_requires_same_scope_current_members_and_smaller_text(self):
        members = [
            {"id": f"lesson.test.{i}", "partition": "project.a", "authority": "project",
             "scope": {"type": "repository"},
             "status": "active", "delivery": {"mode": "dynamic"}, "statement": "rule " * 100,
             "triggers": ["a"], "safe_path": ["preserve evidence"], "exceptions": []}
            for i in range(2)
        ]
        review = {
            "partition": "project.a",
            "signatures": {row["id"]: composite_signature(row) for row in members},
            "text": "Approved compact example.",
            "checks": {row["id"]: {"condition": True, "action": True, "exceptions": True}
                       for row in members},
        }
        self.assertTrue(reviewed_composite(members, review, set(review["signatures"]), len))
        self.assertFalse(reviewed_composite(members, review, {"lesson.test.0"}, len))
        members[1]["partition"] = "project.b"
        self.assertFalse(reviewed_composite(members, review, set(review["signatures"]), len))
        members[1]["partition"] = "project.a"
        members[1]["statement"] += " new required behavior"
        self.assertFalse(reviewed_composite(members, review, set(review["signatures"]), len))
