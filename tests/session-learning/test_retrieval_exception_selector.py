from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/session-learning"))
from retrieval_exception_selector import budget_choice, explicit_intents


def lesson(index):
    return {"id": f"lesson.fixture.{index}", "authority": "project", "statement": "x" * 1100,
            "safe_path": [], "exceptions": []}


class ExceptionSelectorTests(unittest.TestCase):
    def test_retains_normal_results_and_adds_only_confirmed_critical_candidates(self):
        records = [lesson(i) for i in range(6)]
        response, expansion = budget_choice(
            "UserPromptSubmit", records, 4000, 3,
            {"lesson.fixture.3", "lesson.fixture.5"}, {"lesson.fixture.3", "lesson.fixture.4"},
        )
        self.assertTrue(expansion)
        self.assertEqual(len(response["_emitted"]), 4)
        self.assertIn("project:lesson.fixture.3", response["_emitted"])
        self.assertNotIn("project:lesson.fixture.4", response["_emitted"])
        self.assertNotIn("project:lesson.fixture.5", response["_emitted"])

    def test_exception_remains_closed_without_an_omitted_confirmed_critical_lesson(self):
        records = [lesson(i) for i in range(5)]
        response, expansion = budget_choice("UserPromptSubmit", records, 4000, 3,
                                            {"lesson.fixture.1"}, {"lesson.fixture.1", "lesson.fixture.3"})
        self.assertFalse(expansion)
        self.assertEqual(len(response["_emitted"]), 3)

    def test_quoted_glossary_is_not_split_into_independent_operations(self):
        self.assertEqual(explicit_intents("Document these glossary phrases: 'one'; 'two'; 'three'."), [])
        self.assertEqual(len(explicit_intents("Apply the migration. Separately, verify the rollback.")), 2)
