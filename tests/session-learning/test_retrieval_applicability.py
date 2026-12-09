import unittest
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/session-learning"))
from retrieval_applicability import ApplicabilityCandidate, applies, load, replay, seed


class ApplicabilityTests(unittest.TestCase):
    def test_subject_and_action_must_be_present_in_same_task(self):
        condition = (("queue", "checkpoint"), ("restart", "resume"))
        self.assertTrue(applies("Review the queue after a restart.", condition))
        self.assertFalse(applies("Rename the queue checkpoint label.", condition))
        self.assertFalse(applies("Restart the server. Separately, rename the queue label.", condition))
        self.assertFalse(applies("Restart the server.\nRename the queue label.", condition))

    def test_word_boundaries_avoid_partial_matches(self):
        self.assertFalse(applies("Remove the debugger logbook.", (("debugger",), ("log",))))

    def test_hook_keeps_explicit_trigger_and_filters_monitoring_grid_edit(self):
        records, conditions, suites = load()
        events = {event[0]: event for event in suites["previous"]}
        with TemporaryDirectory() as directory:
            roots, home, data = seed(Path(directory), records)
            for arm, expected in (("bm25", {"queue", "migration"}), ("bm25_plus", set())):
                candidate = ApplicabilityCandidate(arm, records, "atlas", conditions)
                direct = replay(candidate, roots["atlas"], home, data, events["queue-literal"],
                                f"{arm}-direct")
                negative = replay(candidate, roots["atlas"], home, data, events["queue-negative"],
                                  f"{arm}-negative")
                self.assertIn("queue", direct["emitted"])
                self.assertEqual(set(negative["emitted"]), expected)
