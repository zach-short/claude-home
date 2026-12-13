"""Local tests for the form and pre-build result checks."""

import json
import unittest

from contract_check import Refusal, form, red, unique_object


ITEM = """## Contract
Surface: logic

### States to reach
- S4. Open the test list.

### Checks that run
- C8 (new, S4). Check the first row.
- C9 (present, S4). Check the row count.
"""

PLAN = """### Measurement protocol
- Metric: duration
- Units: seconds
- Direction: higher
- Minimum acceptable result: 10
- Stretch target: 15
- Baseline: 8
- Protected checks: C9
- Workload: local file A
- Environment: host A
- Timing boundaries: open to close
- Warm-up: 1
- Repetitions: 10
- Comparison statistic: median
- Budget: 10 minutes and two attempts
"""


class FormTests(unittest.TestCase):
    def test_scope(self):
        self.assertEqual(form(ITEM + "## Next\nMode: Invalid")["mode"], "Standard")
        for item in ("~~~md\n" + ITEM + "~~~", ITEM * 2,
                     ITEM.replace("logic", "unknown"), ITEM.replace("logic", "motion"),
                     ITEM.replace("logic", "logic\nMode: Unknown"),
                     ITEM.replace("C9", "C8"), ITEM.replace("S4.", "S5."),
                     ITEM.replace("present", "untested")):
            with self.subTest(item=item), self.assertRaises(Refusal):
                form(item)

    def test_optimization(self):
        item = ITEM.replace("logic", "logic\nMode: Optimize") + PLAN
        self.assertEqual(form(item)["mode"], "Optimize")
        for field in PLAN.splitlines()[1:]:
            with self.subTest(field=field), self.assertRaises(Refusal):
                form(item.replace(field + "\n", ""))
        for invalid in (item.replace("higher", "lower"), item.replace("15", "9"),
                        item.replace("checks: C9", "checks: C10")):
            with self.assertRaises(Refusal):
                form(invalid)


class RedTests(unittest.TestCase):
    def setUp(self):
        self.contract = dict(form(ITEM), item_sha256="hash")
        self.results = {"base": "base", "item_sha256": "hash",
                        "states": {"S4": "reached"},
                        "checks": {"C8": "assertion-failed", "C9": "pass"}}

    def test_binding(self):
        red(self.contract, self.results, "base")
        for change in ({"base": "other"}, {"item_sha256": "other"},
                       {"states": {}}, {"states": {"S4": True}}, {"checks": None},
                       {"checks": {"C9": "pass"}}, {"checks": {"C8": 1, "C9": "pass"}},
                       {"checks": dict(self.results["checks"], C7="pass")}):
            with self.subTest(change=change), self.assertRaises(Refusal):
                red(self.contract, dict(self.results, **change), "base")

    def test_repeated_ids(self):
        with self.assertRaises(Refusal):
            json.loads('{"checks":{"C8":"pass","C8":"assertion-failed"}}',
                       object_pairs_hook=unique_object)


if __name__ == "__main__":
    unittest.main()
