from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/session-learning"))
from retrieval_exception_selector import (
    emitted_ids, refined_budget_choice, verified_confirmation_fields, confirmation_order,
)


def lesson(index):
    return {"id": f"lesson.fixture.{index}", "authority": "project", "statement": "x" * 1100,
            "safe_path": [], "exceptions": []}


class RefinedSelectorTests(unittest.TestCase):
    def test_corroborated_lexical_leader_is_not_overruled_by_raw_evidence(self):
        self.assertGreater(confirmation_order(False, 8.62, 0, lexical_first=True),
                           confirmation_order(False, 8.26, 4.41, lexical_first=True))

    def test_confirmation_indexes_verified_outcome_and_correction(self):
        record = {"provenance": [{"evidence_id": "proof"}]}
        evidence = {"proof": {"corrected_behavior": "Register installation journals.",
                              "outcome": "The remaining addon was removed."},
                    "other": {"outcome": "Unlinked sentinel."}}
        fields = verified_confirmation_fields(record, evidence)
        self.assertTrue(any("journal" in phrase for phrase, _ in fields))
        self.assertTrue(any("addon" in phrase for phrase, _ in fields))
        self.assertFalse(any("sentinel" in phrase for phrase, _ in fields))

    def test_critical_matches_displace_unconfirmed_normal_item_when_slots_are_full(self):
        ranked = [lesson(index) for index in range(6)]
        required = {"lesson.fixture.1", "lesson.fixture.3", "lesson.fixture.4", "lesson.fixture.5"}
        result, expanded = refined_budget_choice("UserPromptSubmit", ranked, 4000, 3, required, required)
        self.assertTrue(expanded)
        self.assertTrue(required <= emitted_ids(result))
        self.assertNotIn("lesson.fixture.2", emitted_ids(result))
        self.assertLessEqual(len(result["hookSpecificOutput"]["additionalContext"]), 8000)

    def test_ordinary_pack_stays_identical_when_extra_critical_is_unconfirmed(self):
        ranked = [lesson(index) for index in range(5)]
        result, raised = refined_budget_choice("UserPromptSubmit", ranked, 4000, 3,
                                               {"lesson.fixture.1"}, {"lesson.fixture.1", "lesson.fixture.3"})
        self.assertFalse(raised)
        self.assertEqual(emitted_ids(result), {"lesson.fixture.0", "lesson.fixture.1", "lesson.fixture.2"})
