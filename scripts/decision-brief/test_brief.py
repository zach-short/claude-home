"""Synthetic fixtures only. All files live in a temporary directory."""

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from brief import Refusal, build, build_task


def decision(name, **changes):
    item = dict(id=name, topic=name, statement="Use the blue test badge.", strength="rule",
                scope={"repo": "sample", "paths": ["Jobs/Signing"]}, status="confirmed",
                check="E07", source="Synthetic meeting 4", decided_by="Fixture owner",
                confirmed="2026-12-10", privacy="project", shareable=True,
                replaces=None, expires=None)
    item.update(changes)
    return item


class BriefTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.directory = self.root / "decisions"
        self.directory.mkdir()
        self.task = dict(role="plan", repo="sample", row="Item 10. Plan job signing.",
                         goal="List the next board items.", contract="Run the sample signing test.",
                         paths=["Jobs/Signing/Request.swift", "Jobs/Signing/Response.swift"],
                         facts=["Synthetic project."], excluded=["Release"], privacy="project",
                         cloud_allowed=True, as_of="2026-12-13", inventory={})
        self.path = self.root / "task.json"
        self.add(decision("K1", topic="badge", statement="Show the test badge only on the home page."))

    def add(self, record):
        data = json.dumps(record).encode()
        name = record["id"]
        (self.directory / (name + ".json")).write_bytes(data)
        self.task["inventory"][name] = hashlib.sha256(data).hexdigest()

    def run_cli(self, destination="cloud"):
        self.path.write_text(json.dumps(self.task))
        return subprocess.run([sys.executable, "-B", Path(__file__).with_name("brief.py"),
                               self.path, self.directory, "--destination", destination],
                              capture_output=True)

    def brief(self, destination="cloud"):
        self.path.write_text(json.dumps(self.task))
        return build(self.path, self.directory, destination)

    def test_project_caller_uses_the_same_validation(self):
        self.assertEqual(build_task(self.task, self.directory, "cloud"), self.brief())
        for change in ({"cloud_allowed": False}, {"extra": "unsupported"}, {"inventory": {}}):
            with self.subTest(change=change), self.assertRaises(Refusal):
                build_task({**self.task, **change}, self.directory, "cloud")

    def test_e07_synthetic_signing(self):
        self.add(decision("Z1", scope={"repo": "*", "paths": ["*"]}, check=None))
        self.add(decision("A1", scope={"repo": "sample", "paths": ["Jobs/Signing/Request.swift"]}))
        self.add(decision("Other", scope={"repo": "other", "paths": ["*"]}, shareable=False))
        self.add(decision("Near", scope={"repo": "sample", "paths": ["Jobs/Sign"]}))
        self.add(decision("Old", status="retired"))
        self.add(decision("Draft", status="draft", confirmed=None))
        first = self.run_cli()
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual(first.stdout, self.run_cli().stdout)
        self.task["paths"].reverse()
        self.task["inventory"] = dict(reversed(list(self.task["inventory"].items())))
        self.assertEqual(first.stdout, self.run_cli().stdout)
        text = first.stdout.decode()
        self.assertEqual([s.split()[1] for s in text.splitlines() if s.startswith("### ")],
                         ["A1", "K1", "Z1"])
        self.assertIn("Show the test badge only on the home page.", text)
        self.assertIn("Do not propose a conflicting item or repeat a settled question.", text)
        self.assertIn("needs the owner's eye", text)
        self.assertNotIn("Fixture owner", text)
        self.assertNotIn("Synthetic meeting", text)

    def test_privacy_precedes_render(self):
        self.add(decision("Local", privacy="private", shareable=False, statement="Restricted fixture."))
        with patch("brief.render") as render:
            with self.assertRaisesRegex(Refusal, "Local processing"):
                self.brief()
            render.assert_not_called()
        run = self.run_cli()
        self.assertEqual(run.returncode, 2)
        self.assertEqual(run.stdout, b"")
        self.assertEqual(json.loads(run.stderr)["reason"], "Local processing required")
        self.assertIn("Restricted fixture.", self.brief("local"))
        self.add(decision("Local", privacy="project", shareable=False))
        with self.assertRaises(Refusal):
            self.brief()
        self.add(decision("Local", privacy="public", shareable=False))
        with self.assertRaises(Refusal):
            self.brief()

    def test_task_permission(self):
        self.task["cloud_allowed"] = False
        with self.assertRaises(Refusal):
            self.brief()
        self.task.update(privacy="private", cloud_allowed=True)
        with self.assertRaises(Refusal):
            self.brief()

    def test_supersession(self):
        self.add(decision("K2", topic="badge", replaces="K1", confirmed="2026-12-11"))
        self.assertNotIn("K1", self.brief())
        self.add(decision("K3", topic="badge", replaces="K2", status="retired",
                          confirmed="2026-12-12"))
        self.assertIn("No matching decisions.", self.brief())

    def test_bad_records(self):
        for change in [dict(topic="badge"), dict(replaces="absent"), dict(replaces="K1"),
                       dict(topic="badge", replaces="K1", confirmed="2026-12-09"),
                       dict(topic="badge", replaces="K1", scope={"repo": "*", "paths": ["*"]}),
                       dict(confirmed="2026-12-14"), dict(expires="2026-12-13"),
                       dict(confirmed=None), dict(privacy="private"), dict(shareable="true"),
                       dict(decided_by=""), dict(source=""), dict(privacy="unknown")]:
            with self.subTest(change=change), self.assertRaises(Refusal):
                self.add(decision("B", **change))
                self.brief()

    def test_cycle_and_branch(self):
        self.add(decision("K2", topic="badge", replaces="K1"))
        self.add(decision("K1", topic="badge", replaces="K2"))
        with self.assertRaises(Refusal):
            self.brief()
        self.add(decision("K1", topic="badge"))
        self.add(decision("K3", topic="badge", replaces="K1"))
        with self.assertRaises(Refusal):
            self.brief()

    def test_inventory(self):
        file = self.directory / "K1.json"
        file.write_bytes(file.read_bytes() + b" ")
        with self.assertRaisesRegex(Refusal, "revision"):
            self.brief()
        file.rename(self.root / "other")
        with self.assertRaisesRegex(Refusal, "inventory"):
            self.brief()
        file.symlink_to(self.root / "other")
        with self.assertRaisesRegex(Refusal, "file"):
            self.brief()

    def test_invalid_input(self):
        for path in ("/Jobs", "../Jobs", "Jobs//Test", "Jobs/./Test", "Jobs/../Test"):
            self.task["paths"] = [path]
            with self.assertRaises(Refusal):
                self.brief()
        self.path.write_text('{"key":1,"key":2}')
        with self.assertRaisesRegex(Refusal, "Duplicate"):
            build(self.path, self.directory, "local")


if __name__ == "__main__":
    unittest.main()
