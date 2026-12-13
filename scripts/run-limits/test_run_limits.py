import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

import run_limits


RUNNER = Path(__file__).with_name("run_limits.py")
PYTHON = str(Path(sys.executable).absolute())


def call(role, code="pass", **limits):
    return {
        "role": role,
        "argv": [PYTHON, "-I", "-c", code],
        "usage_units": 0,
        **limits,
    }


class RunLimitsTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.work = self.root / "work"
        self.work.mkdir()
        self.output = self.root / "attempt"
        self.plan = {
            "authorized": True,
            "network": "off",
            "account_connectors": [],
            "write_root": str(self.root),
            "cwd": str(self.work),
            "allowed_executables": [PYTHON],
            "budget": {
                "seconds": 8, "max_attempts": 3,
                "usage_units": 3, "verification_reserve_seconds": 1,
            },
            "calls": [call("build"), call("check")],
        }

    def invoke(self, environment=None, raw_plan=None):
        source = self.root / "plan.json"
        source.write_text(json.dumps(self.plan) if raw_plan is None else raw_plan, encoding="utf-8")
        result = subprocess.run(
            [PYTHON, "-I", str(RUNNER), str(source), str(self.output)],
            capture_output=True, text=True, env=environment or {}, timeout=12,
        )
        report = json.loads(result.stdout)
        self.assertEqual(result.stderr, "")
        self.assertEqual(result.returncode, 0 if report["status"] == "done" else 1)
        evidence = self.output / "result.json"
        if evidence.exists():
            self.assertEqual(report, json.loads(evidence.read_text(encoding="utf-8")))
        return report

    def assert_stopped(self, report, status, reason, attempts):
        self.assertEqual((report["status"], report["reason"]), (status, reason))
        self.assertEqual(len(report["attempts"]), attempts)
        self.assertFalse(report["verification_complete"])

    def test_successful_build_and_check(self):
        self.plan["calls"] = [
            call("build", "import os; assert 'USER' not in os.environ; print('built')",
                 usage_units=1),
            call("check", "import sys; print('checked', file=sys.stderr)", usage_units=2),
        ]
        report = self.invoke(environment={"USER": "dummy"})
        self.assertEqual(report["status"], "done")
        self.assertTrue(report["verification_complete"])
        self.assertEqual(report["allocated_usage_units"], 3)
        self.assertEqual((self.output / "attempt-001.log").read_bytes(), b"built\n")
        self.assertEqual((self.output / "attempt-002.log").read_bytes(), b"checked\n")

    def test_exit_after_output_closes_before_next_poll(self):
        argv = call("check", "import os, time; os.close(1); os.close(2); time.sleep(0.1)")["argv"]
        # Exaggerate the polling interval so the race needs no millisecond timing.
        with patch.object(run_limits, "POLL_SECONDS", 2):
            start = time.monotonic()
            result = run_limits.run_call(
                argv, self.work, self.root / "early.log", start, start + 1, "wall_deadline", 3,
            )
        self.assertEqual(result, ("done", "process_succeeded", 0))

    def test_closed_output_still_obeys_deadlines(self):
        for wall, silent, reason in ((0.5, 3, "wall_deadline"), (3, 0.5, "silent_deadline")):
            with self.subTest(reason=reason):
                self.output = self.root / reason
                self.plan["calls"] = [call(
                    "check", "import os, time; os.close(1); os.close(2); time.sleep(10)",
                    wall_seconds=wall, silent_seconds=silent, usage_units=1,
                )]
                report = self.invoke()
                self.assert_stopped(report, "timeout", reason, 1)
                self.assertEqual(report["attempts"][0]["reason"], reason)
                self.assertEqual(report["allocated_usage_units"], 1)

    def test_wall_limit_preserves_partial_work_and_prevents_next_call(self):
        self.plan["calls"] = [
            call(
                "build",
                "import time; from pathlib import Path; "
                "Path('partial').write_text('saved'); "
                "exec(\"while True:\\n print('working', flush=True); time.sleep(0.02)\")",
                wall_seconds=0.8, silent_seconds=0.5,
            ),
            call("build", "raise AssertionError('next build must not run')"),
            call("check"),
        ]
        report = self.invoke()
        self.assert_stopped(report, "timeout", "wall_deadline", 1)
        self.assertEqual((self.work / "partial").read_text(), "saved")
        self.assertIn(b"working", (self.output / "attempt-001.log").read_bytes())

    def test_silent_limit_ends_same_process_group(self):
        self.plan["calls"] = [
            call(
                "build",
                "import subprocess, sys, time; "
                "subprocess.Popen([sys.executable, '-c', "
                "\"import pathlib, time; time.sleep(1.5); pathlib.Path('late').touch()\"]); "
                "print('start', flush=True); time.sleep(10)",
                wall_seconds=3, silent_seconds=0.6,
            ),
            call("check"),
        ]
        report = self.invoke()
        self.assert_stopped(report, "timeout", "silent_deadline", 1)
        self.assertEqual((self.output / "attempt-001.log").read_bytes(), b"start\n")
        time.sleep(1.5)
        self.assertFalse((self.work / "late").exists())

    def test_verification_time_reserve_stops_build(self):
        self.plan["budget"].update(seconds=1.2, verification_reserve_seconds=0.6)
        self.plan["calls"] = [call("build", "import time; time.sleep(10)"), call("check")]
        report = self.invoke()
        self.assert_stopped(report, "timeout", "verification_time_reserve", 1)

    def test_total_deadline_stops_check(self):
        self.plan["budget"].update(seconds=0.9, verification_reserve_seconds=0.3)
        self.plan["calls"] = [call("build"), call("check", "import time; time.sleep(10)")]
        report = self.invoke()
        self.assert_stopped(report, "timeout", "total_time_budget", 2)

    def test_attempt_cap_reserves_check_slot(self):
        self.plan["budget"]["max_attempts"] = 2
        self.plan["calls"] = [call("build"), call("build"), call("check")]
        report = self.invoke()
        self.assert_stopped(report, "limit_reached", "attempt_budget", 1)
        self.assertEqual(report["attempts"][0]["status"], "done")

    def test_usage_cap_reserves_check_units(self):
        self.plan["calls"] = [
            call("build", usage_units=1), call("build", usage_units=1),
            call("check", usage_units=2),
        ]
        report = self.invoke()
        self.assert_stopped(report, "limit_reached", "usage_budget", 1)
        self.assertEqual(report["allocated_usage_units"], 1)

    def test_nonzero_check_retains_output_without_verification(self):
        self.plan["calls"] = [call("build"), call("check", "print('check failed'); exit(4)")]
        report = self.invoke()
        self.assert_stopped(report, "failed", "process_failed", 2)
        self.assertEqual(report["attempts"][-1]["exit_code"], 4)
        self.assertEqual((self.output / "attempt-002.log").read_bytes(), b"check failed\n")

    def test_metered_presence_including_empty_values_and_extra_names(self):
        self.plan["metered_env_names"] = ["SAMPLE_METER"]
        for name, value in [("OPENAI_API_KEY", "private-dummy-marker"),
                            ("ANTHROPIC_API_KEY", ""), ("SAMPLE_METER", "private-dummy-marker")]:
            with self.subTest(name=name):
                self.output = self.root / name
                report = self.invoke(environment={name: value})
                self.assert_stopped(report, "refused", "metered_configuration_present", 0)
                self.assertNotIn("private-dummy-marker", json.dumps(report))
                self.assertNotIn(name, json.dumps(report))

    def test_explicit_connector_free_authorization(self):
        cases = [
            ("account_connectors", [], None, "connector_state_required"),
            ("account_connectors", [], ["private-dummy-connector"], "account_connector_present"),
            ("authorized", True, False, "authorization_required"),
            ("network", "off", "on", "offline_environment_required"),
            ("allowed_executables", [PYTHON], ["/usr/bin/true"], "executable_not_authorized"),
        ]
        for index, (key, original, value, reason) in enumerate(cases):
            with self.subTest(key=key, reason=reason):
                self.output = self.root / str(index)
                self.plan[key] = value
                report = self.invoke()
                self.assert_stopped(report, "refused", reason, 0)
                self.assertNotIn("private-dummy-connector", json.dumps(report))
                self.plan[key] = original

    def test_missing_connector_state(self):
        del self.plan["account_connectors"]
        self.assert_stopped(self.invoke(), "refused", "invalid_plan_fields", 0)

    def test_output_symlink_escape_and_existing_output(self):
        self.output = self.root / "link"
        self.output.symlink_to(self.root.parent, target_is_directory=True)
        self.output /= self.root.name
        self.assert_stopped(self.invoke(), "refused", "output_outside_write_root", 0)
        self.output = self.root / "attempt"
        self.output.mkdir()
        self.assert_stopped(self.invoke(), "refused", "output_unavailable", 0)

    def test_duplicate_plan_fields_and_invalid_deadline(self):
        self.assert_stopped(
            self.invoke(raw_plan='{"authorized": true, "authorized": false}'),
            "refused", "duplicate_plan_field", 0,
        )
        self.plan["calls"][0]["wall_seconds"] = float("nan")
        self.assert_stopped(self.invoke(), "refused", "invalid_time_limit", 0)


if __name__ == "__main__":
    unittest.main()
