import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "agent-board"


def run(*args):
    p = subprocess.run([sys.executable, "-m", "board", *args], capture_output=True, text=True)
    return p.returncode, json.loads(p.stdout)


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)

    def write_board(self, text, items=()):
        (self.tmp / "BOARD.md").write_text(text)
        (self.tmp / "items").mkdir()
        for name in items:
            (self.tmp / "items" / f"{name}.md").write_text(f"# {name}\n")

    def test_list_example(self):
        code, out = run("list", "--dir", str(EXAMPLE))
        self.assertEqual(code, 0)
        self.assertEqual([r["cells"]["id"] for r in out["rows"]], ["WEB-1", "WEB-2", "WEB-3", "API-1", "DOC-1"])

    def test_eligible_open_rows(self):
        self.write_board("| id | title | status |\n|---|---|---|\n| X-1 | a | OPEN |\n"
                         "| X-2 | b | BUILT |\n| X-3 | c | OPEN |\n", items=["X-1", "X-2", "X-3"])
        code, out = run("eligible", "--dir", str(self.tmp))
        self.assertEqual(code, 0)
        self.assertEqual(out["eligible"], ["X-1", "X-3"])

    def test_doctor_clean_board(self):
        self.write_board("| id | status |\n|---|---|\n| X-1 | OPEN |\n", items=["X-1"])
        code, out = run("doctor", "--dir", str(self.tmp))
        self.assertEqual((code, out["findings"]), (0, []))

    def test_missing_board(self):
        code, out = run("eligible", "--dir", str(self.tmp))
        self.assertEqual(code, 2)
        self.assertIn("error", out)


if __name__ == "__main__":
    unittest.main()
