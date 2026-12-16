import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import outcomes as b6
import scorecard


class ScorecardTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.ledger = self.root / ".local/state/agent-outcomes/outcomes.jsonl"

    def cli(self, *args, ok=True):
        result = subprocess.run(
            [sys.executable, "-B", scorecard.__file__, *args],
            env=dict(os.environ, HOME=str(self.root)), text=True, capture_output=True,
        )
        self.assertEqual(result.returncode, 0 if ok else 1, result.stderr)
        return result.stdout

    def write(self, key, engine, status="pass", size="small", pair="a", *extra, ok=True):
        self.cli("record", key, engine, "Example", "fix", size, status,
                 "--pair", pair*64, *extra, ok=ok)

    def test_replay_after_acceptance_and_follow_up(self):
        row = ("test/42", "codex", "pass", "small", "a",
               "--first-request-at", "2025-01-01T08:00:00Z",
               "--started-at", "2025-01-01T08:00:20Z", "--finished-at", "2025-01-01T08:01:00Z",
               "--first-pass", "yes", "--fix-rounds", "0")
        self.write(*row)
        self.cli("accept", "test/42", "2025-01-01T08:00:40Z", ok=False)
        self.cli("accept", "test/42", "2025-01-01T08:01:15Z")
        self.cli("accept", "test/42", "2025-01-01T08:02:00Z", ok=False)
        b6.update_follow_up(self.ledger, "test/42", "day_7", {"regressions": 0})
        self.write(*row)
        report = self.cli("report")
        self.assertIn("Time to pass 40 (n=1), request to acceptance 75 (n=1)", report)
        self.assertIn("Day 7 with regressions 0/1", report)
        self.assertIn("test/42 day_30", report)
        self.assertNotIn("test/42 day_7", report)
        self.assertEqual(self.ledger.stat().st_mode & 0o077, 0)
        self.assertEqual(self.ledger.parent.stat().st_mode & 0o077, 0)

    def test_match_requires_same_work_and_no_duplicate_attempt(self):
        self.write("p/1", "claude", "pass", "small", "a", "--wall-seconds", "40")
        self.write("p/2", "codex", "pass", "large")
        self.write("p/3", "codex", "pass", "small", "b")
        self.write("q/4", "codex")
        self.assertIn("Matched comparisons: 0", self.cli("report"))
        self.write("p/5", "codex", "pass", "small", "a", "--wall-seconds", "55")
        self.assertIn("(40s vs 55s)", self.cli("report"))
        self.write("p/6", "codex", "pass", "small", "a", "--wall-seconds", "2")
        self.assertIn("Matched comparisons: 0", self.cli("report"))

    def test_failures_do_not_win_on_speed(self):
        self.write("p/1", "claude", "pass", "small", "a", "--wall-seconds", "40")
        self.write("p/2", "codex", "fail", "small", "a", "--wall-seconds", "2")
        self.write("p/3", "codex", "held", "small", "b")
        report = self.cli("report")
        self.assertIn("fail 1, held 1", report)
        self.assertNotIn("Time to pass 2", report)
        self.assertIn("First pass ?", report)
        self.assertNotIn("40s vs 2s", report)
        self.cli("accept", "p/2", "2025-01-01T08:01:15Z", ok=False)

    def test_invalid_data_and_conflicts(self):
        self.write("p/a", "codex", "pass", "small", "a", "--first-pass", "yes",
                   "--fix-rounds", "1", ok=False)
        self.write("p/a", "codex", "pass", "small", "a", "--review-seconds", "2",
                   "--wall-seconds", "1", ok=False)
        self.write("p/a", "codex", pair="z", ok=False)
        self.write("p/a", "codex", "stopped")
        self.write("p/a", "codex", "pass", ok=False)
        self.assertEqual(len(b6.read_records(self.ledger)), 1)

    def test_quality_then_tokens_then_time(self):
        def sample(engine, quality, tokens, seconds):
            return {"engine": engine, "model": "Example", "wall_seconds": seconds,
                    "comparison": {"quality": quality, "total_tokens": tokens,
                                   "verdict": "pass", "effort": "medium"}}
        a = sample("claude", 95, 1000, 100)
        b = sample("codex", 90, 10, 1)
        for left, right in [(a, b), (b, a)]:
            self.assertEqual(scorecard.decide(left, right), "claude/Example/medium wins on quality")
        b["comparison"]["quality"] = 95
        b["wall_seconds"] = 300
        self.assertEqual(scorecard.decide(a, b), "codex/Example/medium wins on tokens")
        b["comparison"]["total_tokens"] = 1000
        self.assertEqual(scorecard.decide(a, b), "claude/Example/medium wins on time")
        b["wall_seconds"] = 100
        self.assertEqual(scorecard.decide(a, b), "tie")
        b["comparison"]["total_tokens"] = None
        self.assertIn("missing tokens", scorecard.decide(a, b))
        a["comparison"]["quality"] = None
        self.assertIn("missing quality", scorecard.decide(a, b))
        a["comparison"]["verdict"] = "fail"
        self.assertIn("wins on required checks", scorecard.decide(a, b))
        b["follow_ups"] = {"day_7": {"regressions": 1}}
        self.assertIn("needs review", scorecard.decide(a, b))
        b["comparison"]["verdict"] = "fail"
        self.assertIn("no winner", scorecard.decide(a, b))

    def test_cli_quality_and_token_validation(self):
        self.write("p/a", "claude", "pass", "medium", "a", "--quality", "101", ok=False)
        self.write("p/a", "claude", "pass", "medium", "a", "--total-tokens", "-1", ok=False)
        self.write("p/a", "claude", "pass", "medium", "a", "--total-tokens", "0", ok=False)
        self.write("p/a", "claude", "pass", "medium", "a", "--quality", "92", "--total-tokens", "123")
        self.write("p/b", "codex", "pass", "medium", "a", "--quality", "92", "--total-tokens", "122")
        self.assertIn("codex/Example/unknown wins on tokens", self.cli("report"))
