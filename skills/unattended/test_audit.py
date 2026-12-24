import json
import tempfile
import unittest
from pathlib import Path

from audit import instant, summarize


class AuditTest(unittest.TestCase):
    def test_window_overlap_and_setting_changes(self):
        start = instant("2026-01-01T09:00:00-05:00")
        end = instant("2026-01-01T14:02:00Z")
        with tempfile.TemporaryDirectory() as directory:
            session = Path(directory) / "run.jsonl"
            agents = session.with_suffix("") / "subagents"
            agents.mkdir(parents=True)

            def row(time, model, effort=None):
                return json.dumps(dict(type="assistant", timestamp=f"2026-01-01T{time}Z",
                                       message=dict(model=model, content="private"),
                                       effort="medium", perTurnEffort=effort)) + "\n"

            (agents / "agent-a.jsonl").write_text(
                row("13:59:59", "early") + row("14:00:00", "one") * 2
                + row("14:01:00", "two", "high") + row("14:02:00", "late"))
            (agents / "agent-b.jsonl").write_text(
                row("14:00:20", "<synthetic>") + row("14:01:59", None) + "{")
            result = summarize([session, session], start, end)
        self.assertEqual(result["counts"], {"one / medium, two / high": 1, "unknown / medium": 1})
        self.assertEqual(result["peak_agents_per_minute"], 2)
        self.assertEqual(result["peak_minutes"], ["2026-01-01T14:01:00+00:00"])
        self.assertEqual(result["unreadable_rows"], 1)
        self.assertNotIn("private", json.dumps(result))

    def test_rejects_ambiguous_time(self):
        with self.assertRaises(ValueError):
            instant("2026-01-01T12:00:00")

    def test_usage_uses_final_counters_and_preserves_unknowns(self):
        with tempfile.TemporaryDirectory() as directory:
            session = Path(directory) / "run.jsonl"
            agents = session.with_suffix("") / "subagents"
            agents.mkdir(parents=True)
            rows = [
                dict(type="assistant", timestamp="2026-01-01T14:00:00Z",
                     message=dict(id=key, model="one", usage=usage))
                for key, usage in [
                    ("a", dict(output_tokens=2)),
                    ("a", dict(output_tokens=7, input_tokens=10, cache_read_input_tokens=30)),
                    ("b", dict(output_tokens=3, input_tokens=5, cache_read_input_tokens=0)),
                ]
            ]
            (agents / "agent-a.jsonl").write_text("\n".join(map(json.dumps, rows)))
            result = summarize([session], instant("2026-01-01T14:00:00Z"), instant("2026-01-01T14:01:00Z"))
        self.assertEqual(result["agents"][0]["tokens"], dict(
            input_tokens=15, output_tokens=10, cache_read_input_tokens=30,
            cache_creation_input_tokens=None))
