import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from rollup.ledger import read_logs
from rollup.summary import build, render_json, render_text

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures"
LOGS = FIXTURES / "logs"


def run_cli(*args):
    return subprocess.run([sys.executable, "-m", "rollup", *args], cwd=ROOT,
                          capture_output=True, timeout=120)


class ReportTest(unittest.TestCase):
    def test_text_report_matches_golden(self):
        out = run_cli("report", str(LOGS))
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(out.stdout, (FIXTURES / "expected.txt").read_bytes())

    def test_json_report_matches_golden(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "report.json"
            out = run_cli("report", str(LOGS), "--json", "--out", str(target))
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertEqual(target.read_bytes(), (FIXTURES / "expected.json").read_bytes())

    def test_streamed_copies_count_once_with_final_usage(self):
        report = build(read_logs(LOGS))
        self.assertEqual(report["messages"], 7)
        self.assertEqual(report["skipped"], 1)
        opus = next(r for r in report["models"] if r["model"] == "claude-opus-5-5")
        self.assertEqual(opus["output"], 310 + 95 + 905)

    def test_empty_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = build(read_logs(tmp))
            self.assertEqual(report["messages"], 0)
            self.assertIn("(none)", render_text(report))
            self.assertEqual(json.loads(render_json(report))["days"], [])

    def test_missing_folder(self):
        out = run_cli("report", str(ROOT / "no-such-folder"))
        self.assertEqual(out.returncode, 2)
        self.assertIn(b"no such folder", out.stderr)


if __name__ == "__main__":
    unittest.main()
