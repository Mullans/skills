from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/session-learning"))
from derived_applicability import derive, applies


class DerivedApplicabilityTests(unittest.TestCase):
    def setUp(self):
        self.cues = derive({
            "title": "Redact credentials in audit exports",
            "triggers": ["export audit records"],
            "statement": "Remove credentials from each audit export before sending it.",
            "safe_path": ["Strip credentials from outgoing audit records."],
        })

    def test_matches_subject_and_action_with_inflection(self):
        self.assertTrue(applies("While exporting audit records, sending credentials discloses them.", self.cues))

    def test_acting_on_display_does_not_inherit_lesson(self):
        self.assertFalse(applies("Rename the credentials column in the audit export dashboard.", self.cues))

    def test_keeps_subject_and_action_in_one_task(self):
        self.assertFalse(applies("Open the audit export. Separately, strip the image border.", self.cues))
