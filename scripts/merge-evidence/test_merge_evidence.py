"""Independent synthetic cases for the inactive B4 evidence format."""

import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

from merge_evidence import validate


def logic():
    return {
        "project": {"view_path_prefixes": ["UI/"], "logic_audit_required": True},
        "row": {"surface": "logic"},
        "candidate": {"revision": "rev2", "first_build_at": "2026-12-13T10:00:00Z",
                      "changed_paths": ["Core/Store.swift"]},
        "evidence": {"gates": {"unit": "pass"}, "audit": "pass"},
    }


def screen():
    record = logic()
    record["candidate"]["changed_paths"].append("UI/Home.swift")
    record["row"].update(surface="screen", required_checks=["a", "b"],
                         required_states=["empty", "full"], required_look_items=["x", "y"],
                         prototype_state="home")
    answers = {
        state: {item: {"crop": f"{state}-{item}.png", "answer": "pass",
                       "observation": "All buttons visible."} for item in ("x", "y")}
        for state in ("empty", "full")
    }
    record["evidence"] = {
        "gates": {"unit": "pass"},
        "checker": {"revision": "rev2", "checks": {"a": "pass", "b": "pass"},
                    "answers": answers},
        "prototype_approval": {"state": "home", "approved_at": "2026-12-13T10:30:00+01:00"},
    }
    return record


def optimize(record=None):
    record = record or logic()
    record["row"].update(
        mode="Optimize", required_states=["empty", "full"], protected_checks={"a": "v1"},
        measurement={"metric": "throughput", "units": "runs/s", "direction": "higher",
                     "minimum_acceptable": 10, "stretch_target": 20,
                     "statistic": "median", "protocol": "fixed"},
    )
    record["evidence"]["verification"] = {
        "independent": True, "protocol": "fixed", "states_exercised": ["full", "empty"],
        "protected_checks": {"a": {"version": "v1", "result": "pass"}},
        "baseline": {"revision": "rev1", "samples": [4, 6]},
        "candidate": {"revision": "rev2", "samples": [9, 11]},
    }
    return record


class EvidenceTests(unittest.TestCase):
    def verdict(self, record, expected="refuse"):
        result = validate(record)
        self.assertIs(result["offline_only"], True)
        self.assertEqual(result["verdict"], expected, result)
        self.assertTrue(result["reason"] and result["detail"])

    def mutations(self, source, changes):
        for path, values in changes.items():
            for value in values:
                with self.subTest(path=path, value=value):
                    record = copy.deepcopy(source)
                    target = record
                    *parents, key = path.split(".")
                    for part in parents:
                        target = target[part]
                    self.assertIn(key, target)
                    target[key] = value
                    self.verdict(record)

    def test_standard_default_and_optional_audit(self):
        record = logic()
        self.verdict(record, "allow")
        del record["evidence"]["audit"]
        self.verdict(record)
        record["project"]["logic_audit_required"] = False
        self.verdict(record, "allow")
        record["evidence"]["audit"] = "fail"
        self.verdict(record)

    def test_required_fields_and_modes(self):
        for value in (None, [], {}, True, 1):
            self.verdict(value)
        self.mutations(logic(), {
            "project.logic_audit_required": [0, 1, "false"],
            "candidate.revision": [None, "", " "],
            "row.surface": ["motion", "unknown", None],
            "evidence.gates": [{}, {"other": "pass"}, {"unit": "pass", "extra": "fail"}],
        })
        self.mutations(optimize(), {"row.mode": ["Standard", "Research", None, "other"]})

    def test_path_components_and_mixed_changes(self):
        record = logic()
        record["candidate"]["changed_paths"] = ["UIHelpers/List.swift"]
        self.verdict(record, "allow")
        self.mutations(record, {
            "candidate.changed_paths": [[], ["Core/A", "ui/B"], ["./UI/B"], ["Core/../UI/B"],
                                        ["/UI/B"], ["UI\\B"], ["UI//B"], [" UI/B"]],
            "project.view_path_prefixes": [[], ["UI"], ["/"], ["../UI/"]],
        })
        self.mutations(screen(), {"candidate.changed_paths": [["Core/B"]]})

    def test_time_and_identity(self):
        self.verdict(screen(), "allow")
        self.mutations(screen(), {
            "evidence.prototype_approval.approved_at": [
                "2026-12-13T10:00:00Z", "2026-12-13T09:30:00-01:00",
                "2026-12-13T08:00:00", "2026-12-13T08:00:00+01:60", "2026-02-30T08:00:00Z",
            ],
            "evidence.prototype_approval.state": ["older"],
            "evidence.checker.revision": ["rev1"],
        })

    def test_every_check_and_state_item_pair(self):
        self.mutations(screen(), {
            "row.required_states": [[], ["empty", "empty"]],
            "row.required_checks": [[], ["other"]],
            "row.required_look_items": [[], ["z"]],
            "evidence.checker.checks": [{"a": "pass"}, {"a": "pass", "b": "fail"}],
            "evidence.checker.answers.full": [{}, {"x": {"answer": "pass"}}],
            "evidence.checker.answers.full.y.answer": ["cannot tell", "fail", True],
            "evidence.checker.answers.full.y.observation": ["", "  "],
            "evidence.checker.answers.full.y.crop": ["", "../image.png"],
        })
        for path in (("full",), ("empty", "x"), ("full", "y", "observation")):
            record = screen()
            target = record["evidence"]["checker"]["answers"]
            for part in path[:-1]:
                target = target[part]
            del target[path[-1]]
            self.verdict(record)

    def test_mandatory_boundary_and_stretch(self):
        record = optimize()
        self.verdict(record, "allow")
        record["row"]["measurement"].update(direction="lower", minimum_acceptable=3,
                                             stretch_target=1)
        run = record["evidence"]["verification"]["candidate"]
        run["samples"] = [3, 3]
        self.verdict(record, "allow")
        run["samples"] = [3, 3.01]
        self.verdict(record)

    def test_measurement_comparability(self):
        self.mutations(optimize(), {
            "row.measurement.statistic": ["mean"],
            "row.measurement.direction": ["unknown"],
            "row.measurement.stretch_target": [10, "20", True],
            "evidence.verification.protocol": ["other"],
            "evidence.verification.independent": [False, 1, "true"],
            "evidence.verification.baseline.revision": ["rev2"],
            "evidence.verification.candidate.revision": ["other"],
            "evidence.verification.candidate.samples": [
                [8, 11], [6, 14], [20], [True, 35], [10, float("inf")], [float("nan"), 22],
                [10, 11, 12], ["11", "12"], [],
            ],
        })

    def test_elapsed_times_cannot_be_negative(self):
        record = optimize()
        record["row"]["measurement"].update(metric="time", units="ms", direction="lower",
                                             minimum_acceptable=3, stretch_target=1)
        record["evidence"]["verification"]["candidate"]["samples"] = [1, 2]
        self.verdict(record, "allow")
        self.mutations(record, {
            "row.measurement.stretch_target": [-1],
            "evidence.verification.candidate.samples": [[-1, 2]],
        })

    def test_optimized_screen_requires_both_evidence_sets(self):
        record = optimize(screen())
        self.verdict(record, "allow")
        self.mutations(record, {
            "evidence.verification.states_exercised": [["full"]],
            "evidence.verification.protected_checks.a.version": ["v2"],
            "evidence.verification.protected_checks.a.result": ["skipped"],
            "evidence.checker.checks.b": ["fail"],
        })

    def test_cli(self):
        script = Path(__file__).with_name("merge_evidence.py")
        valid = json.dumps(logic()).encode()
        duplicate = valid.replace(b'"unit":', b'"unit":"fail","unit":')
        for data, code in ((valid, 0), (duplicate, 1), (b"", 1), (b"\xff", 1), (valid * 2, 1)):
            with self.subTest(data=data):
                run = subprocess.run([sys.executable, "-B", str(script)], input=data,
                                     capture_output=True, timeout=10)
                self.assertEqual(run.returncode, code, run.stderr)
                self.assertEqual(run.stderr, b"")
                result = json.loads(run.stdout)
                self.assertIs(result["offline_only"], True)
                self.assertEqual(result["verdict"], "refuse" if code else "allow")


if __name__ == "__main__":
    unittest.main()
