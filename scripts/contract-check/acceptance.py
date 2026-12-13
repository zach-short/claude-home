"""Qualify the CLI against the adjacent B1 fixtures."""

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


HERE = Path(__file__).resolve().parent
FIXTURES = HERE.parents[2] / "opportunity-research/docs/kessik-platform/eval-set/contracts"
ITEMS = FIXTURES / "items"
BASE = "synthetic-base"


def observe(item, capture, cwd):
    """Only the reviewed probe runs. Item text never supplies executable arguments."""
    shutil.copyfile(FIXTURES / "probe.py", cwd / "probe.py")
    (cwd / "capture.json").write_text(json.dumps(capture))

    def probe(*args):
        result = subprocess.run([sys.executable, "-IB", "probe.py", *args],
                                cwd=cwd, capture_output=True, text=True, timeout=10)
        if result.returncode == 0:
            return "reached" if args[0] == "reach" else "pass"
        if result.returncode == 1 and result.stdout.startswith("assertion failed:"):
            return "assertion-failed"
        return "error"

    return {
        "base": BASE,
        "item_sha256": hashlib.sha256(item.read_bytes()).hexdigest(),
        "states": {s: probe("reach", s) for s in ("S1", "S2", "S3")},
        "checks": {
            "C1": probe("check", "S2", "entry_count", "1"),
            "C2": probe("check", "S2", "error_visible", "false"),
            "C3": probe("check", "S3", "empty_visible", "true"),
        },
    }


class Acceptance(unittest.TestCase):
    def check_cli(self, expected, *args):
        process = subprocess.run([sys.executable, "-B", HERE / "contract_check.py", *args],
                                 capture_output=True, text=True, timeout=10)
        report = json.loads(process.stdout)
        self.assertEqual(report["verdict"], expected["verdict"], report)
        self.assertEqual(process.returncode, int(expected["verdict"] == "reject"))
        if process.returncode:
            self.assertEqual(report["reason"], expected["rule"])
            self.assertEqual(report.get("witness"), expected.get("witness"))

    def test_form(self):
        expected = json.loads((FIXTURES / "expected-verdicts.json").read_text())["form"]
        self.assertEqual(set(expected), {item.stem for item in ITEMS.glob("*.md")})
        for name, verdict in expected.items():
            with self.subTest(name=name):
                self.check_cli(verdict, "form", ITEMS / (name + ".md"))

    def test_red(self):
        expected = json.loads((FIXTURES / "expected-verdicts.json").read_text())["red_run"]
        captures = json.loads((FIXTURES / "red-captures.json").read_text())
        self.assertEqual(set(expected), set(captures))
        item = ITEMS / "standard-logic.md"
        for name, capture in captures.items():
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                cwd = Path(directory)
                results = cwd / "results.json"
                results.write_text(json.dumps(observe(item, capture, cwd)))
                self.check_cli(expected[name], "red", item, results, "--base", BASE)


if __name__ == "__main__":
    unittest.main()
