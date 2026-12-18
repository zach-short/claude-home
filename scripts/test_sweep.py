import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from sweep import HEADER, ROUTES, inventory, route

SCRIPT = Path(__file__).with_name("sweep.py").resolve()


class Sweep(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Example")
        self.git("config", "user.email", "test@example.invalid")
        self.commit("button", "old")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, text=True).strip()

    def commit(self, name, content):
        (self.root / name).write_text(content)
        self.git("add", name)
        self.git("commit", "-qm", "fixture")
        return self.git("rev-parse", "HEAD")

    def call(self, *args, record=None, code=0):
        result = subprocess.run([sys.executable, "-B", SCRIPT, *args], cwd=self.root,
                                input=json.dumps(record), capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr)
        return json.loads(result.stdout) if result.stdout else None

    def test_seven_items(self):
        board = "| " + " | ".join(HEADER) + " |\n"
        board += "| 4 | Earlier | HELD: owner | none | no vendor | |\n"
        board += "| 5 | Closed | DONE: see ledger | Default | work | | |\n"
        for n in (242, 243, 249, 250, 294, 564, 567):
            status = "IN FLIGHT, phase one" if n > 500 else "OPEN (part)" if n == 249 else "OPEN"
            board += f"| {n} | Change | {status} | Default | work | owner | file |\n"
        (self.root / "PASSOFF.md").write_text(board)
        rows = self.call("scan")["rows"]
        self.assertEqual([int(r["#"]) for r in rows], [242, 243, 249, 250, 294, 564, 567])
        self.assertEqual(rows[1]["Waits on"], "owner")
        self.assertEqual(len(self.call("scan")["inspect_dependencies"]), 2)
        self.assertRaises(ValueError, list, inventory(board + "42 | x | IN FLIGHT | Default | x | | a |"))
        self.assertRaises(ValueError, list, inventory(board + board))
        self.assertRaises(ValueError, list, inventory(board.replace("OPEN", "UNKNOWN")))

    def test_unavailable_and_pinned(self):
        config = json.loads(ROUTES.read_text())
        self.assertEqual(route(config, "Default", ["codex", "claude"], "Opus 5.5")["provider"], "claude")
        config["routes"].pop("claude")
        self.assertEqual(route(config, "Default", ["claude", "codex"])["provider"], "codex")
        self.assertIn("hold", route(config, "Default", ["claude", "codex"], "Opus 5.5"))
        self.assertIn("hold", route(config, "Deep", ["codex"]))
        self.assertIn("hold", route(config, "Default", ["codex"], critical=True))
        self.assertIn("hold", route(config, "Default", ["agy"]))
        self.assertIn("hold", route(config, "Default", []))

    def test_interruption(self):
        record = dict(goal="Review", limits="one attempt left", next="check",
                      items={"1": "done at a", "2": "owner approval", "3": "check preview"})
        self.call("save", "--version", "0", record=record)
        self.commit("button", "new")
        resumed = self.call("show")
        self.assertIn("head", resumed["changed"])
        self.assertEqual(resumed["record"], record)
        self.call("save", "--version", "0", record=record, code=1)
        self.call("save", "--version", "1", record=dict(record, items={"1":"done"}), code=1)
        self.call("save", "--version", "1", record=dict(record, limits="five more"), code=1)
        for change in (None, "approved"):
            self.call("save", "--version", "1",
                      record=dict(record, items={**record["items"], "2": change}), code=1)
        self.assertEqual(self.call("show")["version"], 1)
        self.call("save", "--version", "1", record=dict(record, next="review"))
        self.assertEqual(self.call("show")["version"], 2)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_resume_with_another_host(self):
        record = dict(goal="Fix registration", limits="local only", next="check",
                      items={"243": "hold on scrub", "294": "specialist review"},
                      decisions=["no production"], reviews=["hold"], budget={"left": 0})
        self.call("save", "--version", "0", record=record)
        update = {k: record[k] for k in ("goal", "limits", "next", "items")}
        self.call("save", "--version", "1", record=update)
        self.assertEqual(self.call("show")["record"], record)
        for change in (dict(decisions=[]), dict(reviews=[]), dict(budget={"left": 1})):
            self.call("save", "--version", "2", record=dict(record, **change), code=1)
        patch = {"items": {"243": "Web checked"}, "next": "test keyboard"}
        (self.root / "PASSOFF.md").write_text("Owner put the release on hold")
        self.call("save", "--version", "2", "--append", record=patch)
        self.assertIn("boards", self.call("show")["changed"])
        expected = dict(record, next="test keyboard",
                        items={"243": "hold on scrub\nWeb checked", "294": "specialist review"})
        self.call("save", "--version", "2", "--append", record=patch, code=1)
        for bad in (None, {"items": {"243": " "}}, {"items": {"new": "ok"}},
                    dict(patch, limits="release"), dict(patch, budget=None)):
            self.call("save", "--version", "3", "--append", record=bad, code=1)
        self.assertEqual(self.call("show")["record"], expected)

    def test_second_edit_on_dirty_path(self):
        record = dict(goal="Review", limits="one", next="verify", items={"1": "held"})
        (self.root / "button").write_text("modified")
        self.call("save", "--version", "0", record=record)
        (self.root / "button").write_text("another change")
        self.assertIn("tracked", self.call("show")["changed"])

    def test_green_docs_and_wrong_product(self):
        base = self.git("rev-parse", "HEAD")
        self.commit("handoff", "Checks passed")
        self.commit("board", "resolved")
        self.assertEqual(self.call("product", base, "HEAD", "button", code=1)["missing"], ["button"])
        self.commit("button", "still wrong")
        self.assertEqual(self.call("product", base, "HEAD", "button")["behavior"], "unverified")


if __name__ == "__main__":
    unittest.main()
