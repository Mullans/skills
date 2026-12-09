"""Model-free verification of the private capture/application case pack."""
import copy
import json
from pathlib import Path
import unittest


PACK = Path(__file__).parent / "evaluation" / "capture_application_cases.json"


def failed_checks(case, source):
    """Run only the trusted reference and near-miss source in this fixture."""
    namespace = {}
    exec(compile(source, "<trusted capture comparison fixture>", "exec"), namespace)
    run = namespace[case["function"]]
    failures = []
    for check in case["checks"]:
        args = copy.deepcopy(check["args"])
        try:
            passed = run(*args) == check["expected"] and args == check["args"]
        except NotImplementedError:
            passed = False
        if not passed:
            failures.append(check["label"])
    return failures


class CaptureApplicationCaseTests(unittest.TestCase):
    def test_all_four_cases_distinguish_the_convention(self):
        pack = json.loads(PACK.read_text(encoding="utf-8"))
        self.assertEqual(1, pack["schema_version"])
        cases = pack["cases"]
        self.assertEqual(4, len({case["id"] for case in cases}))
        self.assertEqual(4, len(cases))
        for case in cases:
            with self.subTest(case=case["id"]):
                self.assertEqual([], failed_checks(case, case["reference"]))
                self.assertEqual(len(case["checks"]), len(failed_checks(case, case["worker"])))
                self.assertTrue(case["near_misses"])
            for name, source in case["near_misses"].items():
                with self.subTest(case=case["id"], alternative=name):
                    self.assertTrue(failed_checks(case, source))
