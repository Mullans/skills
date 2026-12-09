from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/session-learning"))
from za4mods_legacy_pairs import replace_target, summarize


class LegacyPairTests(unittest.TestCase):
    def test_replaces_only_target_and_keeps_background(self):
        target = {"id": "old", "statement": "Original wording"}
        other = {"id": "other", "statement": "Competing lesson"}
        recapture = {"id": "new", "statement": "Recaptured wording"}
        self.assertEqual(replace_target([target, other], "old", recapture), [recapture, other])

    def test_background_emissions_are_unjudged(self):
        rows = [
            {"applicable": True, "matched": True, "impact": 4, "background": ["other"], "context_chars": 50},
            {"applicable": False, "matched": True, "impact": 4, "background": [], "context_chars": 10},
        ]
        result = summarize(rows)
        self.assertEqual((result["correct"], result["target_extraneous"], result["unjudged_emissions"]), (1, 1, 1))
        self.assertEqual(result["weighted_correct"], 4)
