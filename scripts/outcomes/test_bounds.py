import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class BoundProof(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.ledger = Path(folder.name) / "results.jsonl"
        self.opt = {
            "baseline_revision": "a0b1c2d", "candidate_revision": "e3f4a5b",
            "baseline": 100, "target": 50, "verified_result": 70, "remaining_gap": 20,
            "metric": "wall time", "unit": "seconds", "direction": "lower",
            "attempts": 2, "elapsed_seconds": 180, "tokens_by_role": None,
            "stop_reason": "bound", "bound_proven": True, "target_attained": False,
            "evidence_path": "proof.json",
        }
        self.record = {"row_id": "sample/5", "engine": "codex", "model": "example",
                       "mode": "optimize", "optimization": self.opt}
        self.packet = {
            "row_id": self.record["row_id"], "author": "builder", "reviewer": "checker",
            "verdict": "confirmed", "claim": "target_excluded", "bound": 60,
            "scope": "one complete export", "constraint": "60 second mandatory waiting period",
            "derivation": "release cannot start before receipt time plus 60 seconds",
            "challenge": "an earlier release fails the required time check",
            "reproduction": "replay the frozen clock at 59 and 60 seconds",
            "review": "confirmed the wait applies to all valid exports",
        }

    def append(self, record, succeeds=True):
        cli = Path(__file__).with_name("outcomes.py")
        result = subprocess.run([sys.executable, "-B", cli, "append", self.ledger],
                                input=json.dumps(record), capture_output=True, text=True, timeout=5)
        self.assertEqual(0 if succeeds else 1, result.returncode, result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(self.ledger.exists(), succeeds)

    def write_packet(self):
        self.packet["measurement"] = {key: self.opt[key] for key in (
            "metric", "unit", "direction", "baseline_revision", "candidate_revision",
            "baseline", "target", "verified_result")}
        raw = json.dumps(self.packet).encode()
        self.proof = self.ledger.parent / "proof.json"
        self.proof.write_bytes(raw)
        self.opt["proof_sha256"] = hashlib.sha256(raw).hexdigest()

    def test_floor_excludes_target_without_proving_optimum(self):
        for value in (None, True):
            self.opt["bound_proven"] = value
            self.append(self.record, succeeds=False)
        for patch in ({"reviewer": "Builder"}, {"claim": "optimum"}, {"bound": 50},
                      {"bound": 71}, {"challenge": " "}, {"verdict": "pending"}):
            saved = self.packet.copy()
            self.packet.update(patch)
            self.write_packet()
            self.append(self.record, succeeds=False)
            self.packet = saved
        self.write_packet()
        self.proof.write_bytes(b"changed")
        self.append(self.record, succeeds=False)
        self.write_packet()
        self.append(self.record)

    def test_ceiling_and_wrong_revision(self):
        self.opt.update(direction="higher", baseline=10, target=50, verified_result=30)
        self.packet.update(claim="optimum", bound=30, scope="one batch",
                           constraint="at most 30 seconds of credited time per batch",
                           derivation="min(elapsed seconds, 30) <= 30",
                           challenge="attempt to credit a 31 second batch",
                           reproduction="replay a batch at 30 and 31 seconds",
                           review="both credited exactly 30 seconds")
        self.write_packet()
        self.opt["candidate_revision"] = "f0f0f0f"
        self.append(self.record, succeeds=False)
        self.write_packet()
        self.append(self.record)
