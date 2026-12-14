import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


CLI = Path(__file__).with_name("outcomes.py")


class OutcomeCLI(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.ledger = Path(folder.name) / "outcomes.jsonl"
        self.sample = {"row_id": "example/1", "engine": "codex", "model": "Example Model"}

    def command(self, name, *args):
        return [sys.executable, str(CLI), name, str(self.ledger), *args]

    def run_cli(self, name, *args, data=None, succeeds=True):
        result = subprocess.run(
            self.command(name, *args), input=data, capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0 if succeeds else 1, result.stderr)
        return result

    def append(self, record=None, *, succeeds=True):
        return self.run_cli(
            "append", data=json.dumps(record if record is not None else self.sample),
            succeeds=succeeds,
        )

    def test_sample_totals_and_follow_ups(self):
        sample = {
            **self.sample,
            "first_request_at": "2026-12-01T08:00:00Z",
            "approved_at": "2026-12-01T04:00:00-05:00",
            "phone_at": "2026-12-01T09:45:00Z",
            "accepted_at": "2026-12-01T10:00:00Z",
            "wall_seconds": 900,
            "owner_minutes": 4,
            "owner_findings": 0,
            "tokens_by_role": {"build": 140, "check": 0, "report": None},
            "usage_before": {"read_at": "2026-12-01T09:00:00Z", "windows": {"seven_day": 0}},
            "usage_after": {"read_at": "2026-12-01T10:00:00Z", "windows": {"seven_day": 1.5}},
            "follow_ups": None,
        }
        self.append(sample)
        self.append(sample)
        self.append({
            **self.sample, "row_id": "example/2", "engine": "claude",
            "tokens_by_role": {"build": 60}, "wall_seconds": 0, "accepted": False,
        })
        self.run_cli("follow-up", "example/1", "day_7", "--regressions", "0")
        self.run_cli("follow-up", "example/1", "day_7", "--maintenance-items", "2")
        records = [json.loads(line) for line in self.ledger.read_text().splitlines()]
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["follow_ups"]["day_7"], {
            "regressions": 0, "maintenance_items": 2,
        })
        totals = json.loads(self.run_cli("totals").stdout)
        self.assertEqual(totals["accepted"], {"yes": 1, "no": 1, "unknown": 0})
        self.assertEqual(totals["tokens_by_role"]["build"], {
            "sum": 200, "known_rows": 2, "unknown_rows": 0,
        })
        self.assertEqual(totals["tokens_by_role"]["check"], {
            "sum": 0, "known_rows": 1, "unknown_rows": 1,
        })
        self.assertEqual(totals["tokens_by_role"]["report"], {
            "sum": None, "known_rows": 0, "unknown_rows": 2,
        })
        self.assertEqual(totals["usage_readings"]["usage_before"], {
            "known_rows": 1, "unknown_rows": 1,
        })
        self.assertEqual(totals["measurements"]["approval_to_phone_seconds"]["sum"], 2700)
        self.assertEqual(totals["measurements"]["request_to_acceptance_seconds"]["sum"], 7200)
        self.assertEqual(totals["follow_ups"]["day_30"]["regressions"]["unknown_rows"], 2)
        self.assertEqual(totals["by_engine_model"][0]["engine"], "claude")
        self.assertEqual(totals["by_engine_model"][1]["rows"], 1)

    def test_follow_up_only_fills_unknown_counts(self):
        original = {**self.sample, "follow_ups": {
            "day_7": {"regressions": 0, "maintenance_items": None}, "day_30": None,
        }}
        self.append(original)
        before = self.ledger.read_bytes()
        self.run_cli("follow-up", "example/1", "day_7", "--maintenance-items", "2",
                     "--regressions", "1", succeeds=False)
        self.assertEqual(self.ledger.read_bytes(), before)
        self.run_cli("follow-up", "example/1", "day_7", "--regressions", "0",
                     "--maintenance-items", "2")
        self.run_cli("follow-up", "example/1", "day_30", "--maintenance-items", "4")
        current = self.ledger.read_bytes()
        self.append(original)
        self.run_cli("follow-up", "example/1", "day_7", "--maintenance-items", "2")
        self.run_cli("follow-up", "example/1", "day_30", "--maintenance-items", "0", succeeds=False)
        self.run_cli("follow-up", "missing", "day_7", "--regressions", "1", succeeds=False)
        self.assertEqual(self.ledger.read_bytes(), current)
        totals = json.loads(self.run_cli("totals").stdout)
        self.assertEqual(totals["rows"], 1)
        counts = totals["follow_ups"]
        self.assertEqual(counts["day_7"]["regressions"]["sum"], 0)
        self.assertEqual(counts["day_7"]["maintenance_items"]["sum"], 2)
        self.assertEqual(counts["day_30"]["maintenance_items"]["sum"], 4)
        self.assertEqual(counts["day_30"]["regressions"]["unknown_rows"], 1)

    def test_baseline_retry_cannot_change_outcome_or_counts(self):
        self.append()
        self.run_cli("follow-up", "example/1", "day_7", "--regressions", "1")
        current = self.ledger.read_bytes()
        self.append()
        self.append({**self.sample, "accepted": True}, succeeds=False)
        for values in ({"regressions": 2}, {"maintenance_items": 0}):
            self.append({**self.sample, "follow_ups": {"day_7": values}}, succeeds=False)
        self.assertEqual(self.ledger.read_bytes(), current)

    def optimization_record(self):
        return {
            **self.sample, "mode": "optimize", "accepted": True,
            "optimization": {
                "metric": "wall time", "unit": "seconds", "direction": "lower",
                "baseline_revision": "a0b1c2d", "candidate_revision": "e3f4a5b",
                "baseline": 100, "target": 50, "verified_result": 70, "remaining_gap": 20,
                "evidence_path": "evidence/timing.json", "attempts": 3, "elapsed_seconds": 180,
                "tokens_by_role": {"build": 100}, "target_attained": False,
                "stop_reason": "budget", "bound_proven": False,
            },
        }

    def test_budget_stop_with_accepted_improvement_and_no_bound(self):
        record = self.optimization_record()
        for stop_reason in ("target_met", "bound"):
            with self.subTest(stop_reason=stop_reason):
                invalid = {**record["optimization"], "stop_reason": stop_reason}
                result = self.append({**record, "optimization": invalid}, succeeds=False)
                self.assertIn("conflicts", result.stderr)
        self.append(record)
        totals = json.loads(self.run_cli("totals").stdout)
        self.assertEqual(totals["accepted"]["yes"], 1)
        self.assertEqual(totals["optimization"]["target_attained"]["no"], 1)
        self.assertEqual(totals["optimization"]["bound_proven"]["no"], 1)
        self.assertEqual(totals["optimization"]["stop_reasons"]["budget"], 1)

    def test_target_met_cannot_hide_a_miss_with_an_unknown_flag(self):
        record = self.optimization_record()
        for index, (direction, result, gap) in enumerate((
            ("lower", 70, 20), ("higher", 30, 20),
            ("lower", 70, None), ("higher", 30, None), ("lower", None, 20),
        )):
            with self.subTest(direction=direction, result=result, gap=gap):
                record["row_id"] = f"miss/{index}"
                record["optimization"].update(
                    direction=direction, verified_result=result, remaining_gap=gap,
                    target_attained=None, stop_reason="target_met",
                )
                rejected = self.append(record, succeeds=False)
                self.assertIn("target_met", rejected.stderr)
        self.assertFalse(self.ledger.exists())

    def test_unknown_attainment_stays_unknown(self):
        for index, (direction, result, gap, reason) in enumerate((
            ("lower", 50, 0, "target_met"), ("higher", 60, None, "target_met"),
            ("lower", 70, 20, "budget"), ("higher", None, None, "budget"),
        )):
            record = self.optimization_record()
            record["row_id"] = f"unknown/{index}"
            record["optimization"].update(
                direction=direction, verified_result=result, remaining_gap=gap,
                target_attained=None, stop_reason=reason,
            )
            self.append(record)
        totals = json.loads(self.run_cli("totals").stdout)
        self.assertEqual(totals["optimization"]["target_attained"]["unknown"], 4)
        self.assertEqual(totals["optimization"]["stop_reasons"]["budget"], 2)

    def test_bad_input_cannot_change_ledger(self):
        self.append()
        original = self.ledger.read_bytes()
        invalid = (
            {**self.sample, "wall_seconds": -1},
            {**self.sample, "wall_seconds": float("inf")},
            {**self.sample, "fix_rounds": True},
            {**self.sample, "tokens_by_role": {"reader": 1}},
            {**self.sample, "phone_at": "2026-12-01T09:00:00"},
            {**self.sample, "phone_at": "2026-12-01T09:00:00Z",
             "approved_at": "2026-12-01T10:00:00Z"},
            {**self.sample, "first_request_at": "2026-12-01T10:00:00Z",
             "approved_at": "2026-12-01T09:00:00Z"},
            {**self.sample, "phone_at": "2026-12-01T11:00:00Z",
             "accepted_at": "2026-12-01T10:00:00Z"},
            {**self.sample, "approved_at": "2026-12-01T11:00:00Z",
             "accepted_at": "2026-12-01T10:00:00Z"},
            {**self.sample, "mode": "optimize"},
            {**self.sample, "transcript": "synthetic text"},
            {**self.sample, "owner_minutes": 0},
        )
        for record in invalid:
            with self.subTest(record=record):
                self.append(record, succeeds=False)
        result = self.run_cli(
            "append", data='{"row_id":"example/2","row_id":"example/3"}', succeeds=False,
        )
        self.assertIn("duplicate field", result.stderr)
        self.run_cli("follow-up", "example/1", "day_7", "--regressions", "-1", succeeds=False)
        self.assertEqual(self.ledger.read_bytes(), original)

    def test_malformed_ledger_refuses_append_and_totals(self):
        self.append()
        original = self.ledger.read_bytes()
        for invalid in (b"{}\n", original, b'{"row_id":', b"\xff\n"):
            with self.subTest(invalid=invalid):
                self.ledger.write_bytes(original + invalid)
                result = self.run_cli("totals", succeeds=False)
                self.assertEqual(result.stdout, "")
                self.assertIn("ledger line 2", result.stderr)
                self.append({**self.sample, "row_id": "example/2"}, succeeds=False)
                self.assertEqual(self.ledger.read_bytes(), original + invalid)

    def test_concurrent_writers_preserve_each_row(self):
        workers = [
            subprocess.Popen(
                self.command("append"), stdin=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            for _ in range(8)
        ]
        for index, worker in enumerate(workers):
            worker.stdin.write(json.dumps({**self.sample, "row_id": f"example/{index}"}))
            worker.stdin.close()
        for worker in workers:
            self.assertEqual(worker.wait(timeout=10), 0, worker.stderr.read())
            worker.stderr.close()
        totals = json.loads(self.run_cli("totals").stdout)
        self.assertEqual(totals["rows"], len(workers))


if __name__ == "__main__":
    unittest.main()
