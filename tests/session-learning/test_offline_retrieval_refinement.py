from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/session-learning"))
import offline_retrieval_refinement as refinement
from offline_retrieval_refinement import (
    DISTRACTOR_TRIGGERS, choose_settings, corpus, operation_view, rank_weak_candidate,
)


class OfflineRefinementTests(unittest.TestCase):
    def test_common_words_removed_only_from_operation_signal(self):
        original = ("the case", {"the", "case"}, {"the", "and", "route"}, ["route.yml"])
        self.assertEqual(operation_view(original),
                         ("the case", {"the", "case"}, {"route"}, ["route.yml"]))

    def test_lexical_evidence_can_qualify_without_action_bonus(self):
        self.assertGreaterEqual(rank_weak_candidate(5.5, False, 5.0, 1.0), 25)
        self.assertLess(rank_weak_candidate(4.0, False, 5.0, 1.0), 25)
        self.assertGreaterEqual(rank_weak_candidate(4.0, True, 5.0, 1.0), 25)

    def test_training_selection_prioritizes_correct_recall(self):
        rows = [
            {"minimum": 3.5, "bonus": 1.0, "quality": {"correct": 8, "extra": 5, "extra_chars": 40}},
            {"minimum": 5.0, "bonus": 1.0, "quality": {"correct": 7, "extra": 0, "extra_chars": 0}},
            {"minimum": 4.5, "bonus": 1.0, "quality": {"correct": 8, "extra": 3, "extra_chars": 30}},
        ]
        self.assertEqual(choose_settings(rows), {"minimum": 4.5, "bonus": 1.0})

    def test_splits_share_only_the_four_distractors(self):
        train, train_events, train_controls, _ = corpus("train", [])
        test, test_events, test_controls, _ = corpus("test", [])
        self.assertEqual((16, 16), (len(train), len(test)))
        self.assertEqual(train.keys() & test.keys(), DISTRACTOR_TRIGGERS.keys())
        self.assertEqual((41, 58), (len(train_events), len(test_events)))
        self.assertEqual(train_controls, test_controls)

    def test_freeze_fingerprint_changes_when_either_fixture_changes(self):
        with TemporaryDirectory() as directory:
            for name in ("FIXTURE", "TEST_FIXTURE"):
                with self.subTest(fixture=name):
                    original = getattr(refinement, name)
                    fixture = Path(directory) / original.name
                    fixture.write_bytes(original.read_bytes())
                    with patch.object(refinement, name, fixture):
                        before = refinement.ranking_fingerprint()
                        fixture.write_bytes(fixture.read_bytes() + b"\n")
                        self.assertNotEqual(before, refinement.ranking_fingerprint())
