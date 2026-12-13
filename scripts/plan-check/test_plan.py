import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from plan_check import parse_board, plan, verify_folded

HERE = Path(__file__).resolve().parent
HEADER = "| # | Task | Status | Model | Lane | Waits on | Files it owns |\n"


class PlanTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "plan.json"
        self.config = {"target": "b:2", "boards": {"a": "a.md", "b": "b.md"}}
        self.board("a", ["-", "1", "1"])
        self.board("b", ["a:3, a:2", "1", "-"])

    def board(self, repo, waits):
        self.path.with_name(repo + ".md").write_text(HEADER + "".join(
            f"| {i} | Test | OPEN | Default | L | {wait} | - |\n"
            for i, wait in enumerate(waits, 1)))

    def check(self):
        self.path.write_text(json.dumps(self.config))
        return plan(self.path)

    def test_diamond(self):
        self.config["holds"] = {"a:1": "Owner question"}
        result = self.check()
        self.assertEqual(result["hold_risks"]["a:1"]["count"], 4)
        self.assertEqual(result["critical_path"], ["a:1", "a:3", "b:1", "b:2"])
        self.assertEqual(result["ready"], ["b:3"])
        self.assertEqual(result["objective_ready"], [])
        self.assertEqual(result["objective_blockers"], ["a:1"])

    def test_side_branch(self):
        self.config["conditions"] = {"scope": {"kind": "sensitive", "rows": ["a:2"], "met": False}}
        self.assertEqual(self.check()["verdict"], "held")
        self.config["conditions"]["scope"]["met"] = True
        self.config["holds"] = {"b:3": "Review"}
        self.assertEqual(self.check()["verdict"], "clear")

    def test_alias(self):
        self.config["aliases"] = {"a:2": "c:9"}
        self.assertIn("c:9", self.check()["scope"])

    def test_invalid(self):
        for wait, reason in [("b:2", "Cycle"), ("x:3", "Unresolved"), ("9", "Unresolved"),
                             ("check", "Unresolved"), ("2, 2", "Repeated")]:
            with self.subTest(wait=wait), self.assertRaisesRegex(ValueError, reason):
                self.board("a", [wait, "1", "-"])
                self.check()

    def test_fail_closed(self):
        self.config["conditions"] = {"ok": {"kind": "owner", "rows": ["a:1"], "met": "false"}}
        with self.assertRaises(ValueError):
            self.check()
        self.path.write_text('{"boards": {}, "boards": {}}')
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            plan(self.path)

    def test_current_spellings(self):
        self.board("a", ["-", "1 (JobsView.swift part)", "2"])
        file = self.path.with_name("a.md")
        file.write_text(file.read_text().replace("OPEN", "DONE, 2026-12-10", 1)
                        .replace("OPEN", "HELD, 2026-12-12: owner decision", 1))
        result = self.check()
        self.assertEqual(result["uncommitted"], ["a:1"])
        self.assertEqual(result["blocked"]["a:2"], ["a:1"])
        self.assertEqual(result["board_held"], ["a:2"])
        self.assertIn("owner decision", result["start_holds"]["a:2"][0])

    def test_folded_rejections(self):
        commits = {}
        text = HEADER + (
            "| 1 | Test | COMMITTED, 2026-12-10, abcdef0 (other) | Default | L | - | - |\n"
            "| 2 | Test | DONE, 2026-12-10 | Default | L | - | - |\n"
            "| 3 | Test | COMMITTED, 2026-12-10, abcdef0 | Default | L | - | - |\n")
        list(parse_board("a", "fixture", text, commits))
        self.assertEqual(set(commits), {"a:3"})
        for name in ("a:1", "a:2", "a:4", "b:3"):
            with self.assertRaisesRegex(ValueError, "No committed archive proof"):
                verify_folded(name, (self.path, commits), {})
        with patch("plan_check.git", return_value=b""):
            with self.assertRaisesRegex(ValueError, "Missing or ambiguous"):
                verify_folded("a:3", (self.path, commits), {})
        with patch("plan_check.git", side_effect=[b"abcdef0" + b"1" * 33, b"commit",
                                                  ValueError("Unreachable")]):
            with self.assertRaisesRegex(ValueError, "Unreachable"):
                verify_folded("a:3", (self.path, commits), {"before": "1" * 40})

    def test_folded_scope(self):
        self.board("a", ["4", "1", "1"])
        self.config["archives"] = {"a": {}}
        with patch("plan_check.archived_board", return_value=(self.path, {})):
            with self.assertRaisesRegex(ValueError, "No committed archive proof for a:4"):
                self.check()
        self.config["archives"] = {"a": dict(checkout="wrong", revision="a" * 40,
                                             before="b" * 40, board="PASSOFF.md")}
        with self.assertRaisesRegex(ValueError, "Invalid pins"):
            self.check()

    def test_cli(self):
        for verdict, code in [("clear", 0), ("held", 1), ("invalid", 2)]:
            if code:
                self.config["holds"] = {f"a:{code * code}": "Question"}
            self.path.write_text(json.dumps(self.config))
            run = subprocess.run([sys.executable, "-B", HERE / "plan_check.py", self.path],
                                 capture_output=True, text=True)
            self.assertEqual(run.returncode, code, run.stderr)
            self.assertEqual(json.loads(run.stdout)["verdict"], verdict)


if __name__ == "__main__":
    unittest.main()
