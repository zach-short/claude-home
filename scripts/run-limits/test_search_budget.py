import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest


class SearchBudget(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "search.db"
        self.cmd = [sys.executable, "-B", str(Path(__file__).with_name("search_budget.py")),
                    str(self.path)]
        self.init = ["init", "--seconds", "600", "--reserve", "100", "--attempts", "3"]
        self.call(*self.init)

    def call(self, *args, ok=True):
        proc = subprocess.run(self.cmd + list(args), capture_output=True, text=True, timeout=8)
        self.assertEqual(proc.returncode, 0 if ok else 1, proc.stderr)
        return json.loads(proc.stdout) if proc.stdout else {}

    def test_parallel_reservation_and_interruption(self):
        children = [subprocess.Popen(self.cmd + ["reserve"], stdout=subprocess.PIPE)
                    for _ in range(3)]
        for child in children:
            child.communicate(timeout=8)
        self.assertEqual(sorted(p.returncode for p in children), [0, 1, 1])
        self.call(*self.init, ok=False)
        self.assertEqual(self.call("reserve", ok=False)["status"], "pending")
        self.call("finish", "2", "gain", ok=False)
        self.call("finish", "1", "flat")
        self.call("finish", "1", "gain", ok=False)
        self.assertEqual(self.call("reserve")["charged"], 2)
        self.call("finish", "2", "flat")
        self.assertEqual(self.call("reserve", ok=False)["status"], "plateau")

    def test_progress_does_not_extend_cap(self):
        for i, outcome in enumerate(("flat", "gain", "gain"), 1):
            self.call("reserve")
            self.call("finish", str(i), outcome)
        self.assertEqual(self.call("reserve", ok=False)["status"], "cap")

    def test_only_one_review_even_after_restart(self):
        self.call("reserve")
        self.call("review", ok=False)
        self.call("finish", "1", "stop")
        self.assertEqual(self.call("review")["status"], "review_reserved")
        for action in ("reserve", "review"):
            self.assertEqual(self.call(action, ok=False)["status"], "closed")

    def test_met_ends_search(self):
        self.call("reserve")
        self.call("finish", "1", "met")
        self.assertEqual(self.call("reserve", ok=False)["status"], "met")

    def test_reserve_and_deadline(self):
        db = sqlite3.connect(self.path)
        self.addCleanup(db.close)
        for field, status in (("cutoff", "verify"), ("deadline", "deadline")):
            with db:
                db.execute(f"UPDATE budget SET {field} = 0")
            self.assertEqual(self.call("reserve", ok=False)["status"], status)
        self.assertEqual(self.call("status")["charged"], 0)
        self.call("review", ok=False)


if __name__ == "__main__":
    unittest.main()
