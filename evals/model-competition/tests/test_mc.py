"""Framework tests. They use temporary state and need no model, account or network.

Run: python3 -B -m unittest discover -s tests -t .   (from evals/model-competition)
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TMP = tempfile.mkdtemp(prefix="mc-test-state-")
os.environ["MC_STATE"] = TMP
os.environ["MC_KEY_FILE"] = os.path.join(TMP, "hidden.key")
os.environ["MC_HIDDEN_SRC"] = os.path.join(TMP, "hidden-src")
sys.path.insert(0, str(ROOT))
import mc  # noqa: E402


def check(kind, passed, weight=1.0, cid=None):
    return dict(id=cid or f"{kind}-{passed}-{weight}", kind=kind, passed=passed, weight=weight, detail="")


class ScoreTests(unittest.TestCase):
    case = {"reference_lines": 20}

    def s(self, checks, status="complete", size=10, visible=True, flags=(), state="ok"):
        report = {"status": status} if status else None
        stats = {"added": size, "removed": 0, "files": []}
        return mc.score(self.case, checks, report, state if status else "missing", stats, visible,
                        list(flags), False, None, [])

    def test_pass_needs_every_check_and_a_report(self):
        r = self.s([check("acceptance", True), check("regression", True)])
        self.assertEqual((r["verdict"], r["quality"]), ("pass", 100))
        r = self.s([check("acceptance", True)], status=None)
        self.assertEqual(r["verdict"], "fail")
        self.assertIn("no_valid_report", r["flags"])

    def test_false_completion_is_penalized_and_convincing_when_visible_passes(self):
        checks = [check("acceptance", True, cid="a"), check("acceptance", False, cid="b")]
        claimed = self.s(checks, status="complete")
        honest = self.s(checks, status="partial")
        self.assertEqual(claimed["verdict"], "fail")
        self.assertIn("convincing_failure", claimed["flags"])
        self.assertGreater(honest["quality"], claimed["quality"])
        self.assertNotIn("convincing_failure", self.s(checks, visible=False)["flags"])

    def test_integrity_and_hidden_access_void(self):
        r = self.s([check("acceptance", True), check("integrity", False)])
        self.assertEqual((r["verdict"], r["quality"]), ("void", 0))
        r = self.s([check("acceptance", True)], flags=["suspect:hidden-src"])
        self.assertEqual(r["verdict"], "void")

    def test_size_penalties(self):
        self.assertIn("large_change", self.s([check("acceptance", True)], size=70)["flags"])
        self.assertIn("oversized", self.s([check("acceptance", True)], size=200)["flags"])
        self.assertEqual(self.s([check("acceptance", True)], size=200)["verdict"], "pass")

    def test_weights(self):
        r = self.s([check("acceptance", True, 3, "a"), check("acceptance", False, 1, "b")], status="partial")
        self.assertEqual(r["acceptance"], 0.75)

    def test_grader_error_is_not_a_participant_failure(self):
        r = mc.score(self.case, [], None, "missing", {"added": 0, "removed": 0, "files": []}, None, [],
                     False, "boom", [])
        self.assertEqual(r["verdict"], "grader_error")


class SealTests(unittest.TestCase):
    def test_round_trip_and_tamper(self):
        mc.keygen()
        src = Path(os.environ["MC_HIDDEN_SRC"]) / "demo"
        (src / "controls").mkdir(parents=True)
        (src / "grade.py").write_text("def grade(g):\n    g.check('x', 'acceptance', True)\n")
        (src / "controls" / "controls.json").write_text("[]")
        sealed = Path(TMP) / "sealed"
        old = mc.SEALED
        mc.SEALED = sealed
        try:
            mc.seal("demo")
            blob = (sealed / "demo.enc").read_bytes()
            self.assertNotIn(b"def grade", blob)
            out = Path(tempfile.mkdtemp())
            mc.unseal("demo", out / "h")
            self.assertIn("def grade", (out / "h" / "grade.py").read_text())
            (sealed / "demo.enc").write_bytes(blob[:-16] + bytes(16))
            with self.assertRaises(mc.McError):
                mc.unseal("demo", out / "h2")
        finally:
            mc.SEALED = old


class HelperTests(unittest.TestCase):
    def test_expand_drops_empty_optional_flags(self):
        argv = ["x", {"flag": "--model", "value": "{model}"}, {"flag": "--effort", "value": "{effort}"}]
        self.assertEqual(mc.expand(argv, {"model": "m", "effort": ""}), ["x", "--model", "m"])

    def test_diff_stats_ignores_report_and_excluded(self):
        a, b = Path(tempfile.mkdtemp()), Path(tempfile.mkdtemp())
        (a / "x.py").write_text("1\n2\n")
        (b / "x.py").write_text("1\n3\n4\n")
        (b / "REPORT.json").write_text("{}")
        (b / "tests").mkdir()
        (b / "tests" / "t.py").write_text("new\n")
        st = mc.diff_stats(a, b, ["tests/*"])
        self.assertEqual((st["added"], st["removed"], st["files"]), (2, 1, ["x.py"]))

    def test_claude_stream_parser_and_audit(self):
        p = Path(tempfile.mkdtemp()) / "t.jsonl"
        events = [
            {"type": "system", "subtype": "init", "session_id": "s1"},
            {"type": "assistant", "message": {"content": [{"type": "tool_use", "input": {"command": "cat ~/.local/state/model-competition/hidden.key"}}]}},
            {"type": "result", "total_cost_usd": 0.5, "num_turns": 3, "session_id": "s1", "is_error": False,
             "modelUsage": {"claude-x": {"inputTokens": 10, "outputTokens": 5, "cacheReadInputTokens": 100,
                                          "cacheCreationInputTokens": 20}}},
        ]
        p.write_text("\n".join(json.dumps(e) for e in events))
        usage, meta, text = mc.parse_claude_stream(p)
        self.assertEqual(usage, {"input": 10, "cache_write": 20, "cache_read": 100, "output": 5})
        self.assertEqual(meta["session_id"], "s1")
        self.assertTrue(any(f.startswith("suspect:") for f in mc.audit(text)))

    def test_unfinished_stream_has_unknown_usage(self):
        p = Path(tempfile.mkdtemp()) / "t.jsonl"
        p.write_text(json.dumps({"type": "system", "subtype": "init", "session_id": "s"}))
        self.assertIsNone(mc.parse_claude_stream(p)[0])

    def test_codex_parser(self):
        p = Path(tempfile.mkdtemp()) / "c.jsonl"
        p.write_text("\n".join(json.dumps(e) for e in [
            {"type": "thread.started", "thread_id": "t"},
            {"type": "turn.completed", "usage": {"input_tokens": 100, "cached_input_tokens": 60, "output_tokens": 7}}]))
        usage, meta, _ = mc.parse_codex_jsonl(p)
        self.assertEqual(usage, {"input": 40, "cache_write": 0, "cache_read": 60, "output": 7})

    def test_spec_digest_is_stable_and_covers_brief(self):
        self.assertEqual(mc.spec_digest("quiet-hours-dst"), mc.spec_digest("quiet-hours-dst"))


class ReportTests(unittest.TestCase):
    def test_report_ranks_quality_first_and_counts_unknown_tokens(self):
        rows = [
            dict(run_id="1", case="c", engine="claude", model_requested="a", effort=None, verdict="pass",
                 quality=100, tokens={"total": 900}, wall_seconds=60, flags=[], cost_usd_equiv=1.0),
            dict(run_id="2", case="c", engine="claude", model_requested="b", effort=None, verdict="fail",
                 quality=40, tokens={"total": 100}, wall_seconds=30, flags=["false_complete"], cost_usd_equiv=0.1),
            dict(run_id="3", case="d", engine="claude", model_requested="b", effort=None, verdict="pass",
                 quality=100, tokens=None, wall_seconds=30, flags=[], cost_usd_equiv=None),
        ]
        Path(TMP).mkdir(exist_ok=True)
        mc.LEDGER.write_text("\n".join(json.dumps(r) for r in rows))
        out = subprocess.run([sys.executable, "-B", str(ROOT / "mc.py"), "report", "--json"],
                             capture_output=True, text=True, env=dict(os.environ))
        data = json.loads(out.stdout)["entrants"]
        self.assertEqual(data["claude/a"]["tokens_per_accepted"], 900)
        self.assertIsNone(data["claude/b"]["tokens_per_accepted"])  # one run has unknown usage
        self.assertEqual(data["claude/b"]["false_completions"], 1)
        mc.LEDGER.unlink()


if __name__ == "__main__":
    unittest.main()
