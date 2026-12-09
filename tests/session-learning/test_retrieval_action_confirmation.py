from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/session-learning"))
from retrieval_action_confirmation import admission, ACTION_GRID, select_configuration


class ActionConfirmationTests(unittest.TestCase):
    def test_weak_lexical_match_requires_independent_action_and_evidence(self):
        settings = {"minimum_lexical": 4.5, "minimum_evidence": 7.5, "balance": 0.0}
        self.assertTrue(admission(False, 6.38, 9.34, True, settings))
        self.assertFalse(admission(False, 6.38, 9.34, False, settings))
        self.assertFalse(admission(False, 6.38, 4.00, True, settings))
        self.assertFalse(admission(False, 2.0, 12.00, True, settings))

    def test_selection_rejects_more_ordinary_expansions(self):
        baseline = {"expanded_other_cases": 0, "critical_correct": 11, "correct": 11}
        candidates = [
            {"settings": ACTION_GRID[0], "summary": {"expanded_other_cases": 1,
              "critical_correct": 13, "correct": 14, "judged_irrelevant_tokens": 0, "exception_tokens": 40}},
            {"settings": ACTION_GRID[1], "summary": {"expanded_other_cases": 0,
              "critical_correct": 12, "correct": 12, "judged_irrelevant_tokens": 50, "exception_tokens": 30}},
        ]
        self.assertEqual(select_configuration(candidates, baseline), ACTION_GRID[1])
