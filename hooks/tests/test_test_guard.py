"""Tests for hooks/test-guard.sh, hooks/lib/test_weakening.py and scripts/test-weakening.py.

Run: python3 -m unittest discover -s hooks/tests
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "hooks", "lib"))
import test_weakening as tw  # noqa: E402

HOOK = os.path.join(ROOT, "hooks", "test-guard.sh")
SCRIPT = os.path.join(ROOT, "scripts", "test-weakening.py")

JS = """describe("cart", () => {
  it("adds", () => {});
  test("removes", () => {});
  it.each([1, 2])("counts %i", () => {});
});
"""
GO = """package x
func TestAdd(t *testing.T) {}
func TestRemove(t *testing.T) {}
func helper() {}
"""


def kinds(findings):
    return sorted(f["kind"] for f in findings)


class Detection(unittest.TestCase):
    def test_paths(self):
        for p in ["web/a.test.ts", "web/a.spec.tsx", "web/e2e/home.ts", "web/e2e/pages.sweep.ts",
                  "backend/x_test.go", "ios/AppTests/CartTests.swift", "tests/test_x.py"]:
            self.assertTrue(tw.is_test_file(p), p)
        for p in ["web/a.ts", "backend/x.go", "ios/App/Cart.swift", "web/testing.ts"]:
            self.assertFalse(tw.is_test_file(p), p)
        for p in [".personal-config.json", "web/vitest.config.ts", "web/playwright.sweep.config.ts",
                  ".github/workflows/ci.yml", ".golangci.yml"]:
            self.assertTrue(tw.is_gate_config(p), p)

    def test_js_counts(self):
        self.assertEqual(tw.count(tw.TESTS, "a.test.ts", JS), 3)
        self.assertEqual(tw.count(tw.SKIPS, "a.test.ts", JS), 0)
        skipped = JS.replace('it("adds"', 'it.skip("adds"')
        self.assertEqual(kinds(tw.compare("a.test.ts", JS, skipped)), ["skip_added"])

    def test_removed_test(self):
        new = JS.replace('  test("removes", () => {});\n', "")
        self.assertEqual(kinds(tw.compare("a.test.ts", JS, new)), ["tests_removed"])

    def test_skip_and_only(self):
        for marker in ['it.skip("adds"', 'it.only("adds"', 'xit("adds"', 'it.todo("adds"']:
            new = JS.replace('it("adds"', marker)
            self.assertIn("skip_added", kinds(tw.compare("a.test.ts", JS, new)), marker)

    def test_conditional_skip_is_fine(self):
        new = JS.replace('  it("adds", () => {});', '  it("adds", () => { test.skip(!SHOTS, "no folder"); });')
        self.assertEqual(tw.compare("a.spec.ts", JS, new), [])
        bare = JS.replace('  it("adds", () => {});', '  it("adds", () => { test.skip(); });')
        self.assertEqual(kinds(tw.compare("a.spec.ts", JS, bare)), ["skip_added"])

    def test_gate_config_does_not_block(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "vitest.config.ts")
            with open(path, "w") as f:
                f.write("a")
            env = dict(os.environ, XDG_STATE_HOME=d, CLAUDE_HOOK_MODE_TEST_GUARD="block")
            p = {"tool_name": "Write", "tool_input": {"file_path": path, "content": "b"}}
            r = subprocess.run(["bash", HOOK], input=json.dumps(p), capture_output=True, text=True, env=env)
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(os.path.join(d, "claude-hooks", "test-guard.jsonl")) as f:
                self.assertEqual(json.loads(f.readline())["action"], "flagged")

    def test_added_test_is_fine(self):
        new = JS.replace("});\n", '  it("new", () => {});\n});\n', 1)
        new = JS + 'it("another", () => {});\n'
        self.assertEqual(tw.compare("a.test.ts", JS, new), [])

    def test_go(self):
        self.assertEqual(kinds(tw.compare("x_test.go", GO, GO.replace("func TestRemove(t *testing.T) {}\n", ""))),
                         ["tests_removed"])
        self.assertEqual(kinds(tw.compare("x_test.go", GO, GO.replace("{}", "{ t.Skip(\"later\") }", 1))),
                         ["skip_added"])

    def test_swift_and_py(self):
        sw = "func testA() {}\nfunc testB() {}\n"
        self.assertEqual(kinds(tw.compare("CartTests.swift", sw, "func testA() {}\n")), ["tests_removed"])
        self.assertEqual(kinds(tw.compare("CartTests.swift", sw, sw.replace("{}", "{ throw XCTSkip() }", 1))),
                         ["skip_added"])
        py = "def test_a():\n    pass\n"
        self.assertEqual(kinds(tw.compare("test_x.py", py, "@pytest.mark.skip\n" + py)), ["skip_added"])

    def test_deleted_file(self):
        self.assertEqual(kinds(tw.compare("a.test.ts", JS, "", deleted=True)), ["tests_removed"])

    def test_gate_config(self):
        self.assertEqual(kinds(tw.compare(".personal-config.json", '{"gate":"a"}', '{"gate":"b"}')), ["gate_config"])
        self.assertEqual(tw.compare(".personal-config.json", "same", "same"), [])

    def test_package_json(self):
        old = '{\n  "scripts": {\n    "test": "vitest run",\n    "dev": "next dev"\n  }\n}\n'
        self.assertEqual(tw.compare("package.json", old, old.replace("next dev", "next dev --turbo")), [])
        self.assertEqual(kinds(tw.compare("package.json", old, old.replace("vitest run", "true"))), ["gate_config"])
        added = old.replace('"dev": "next dev"', '"dev": "next dev",\n    "e2e:sweep": "playwright test"')
        self.assertEqual(tw.compare("package.json", old, added), [])

    def test_ordinary_file(self):
        self.assertEqual(tw.compare("web/a.ts", "it(1)", ""), [])


class Hook(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.state = os.path.join(self.tmp.name, "state")
        self.file = os.path.join(self.tmp.name, "cart.test.ts")
        with open(self.file, "w") as f:
            f.write(JS)

    def tearDown(self):
        self.tmp.cleanup()

    def run_hook(self, payload, mode):
        env = dict(os.environ, XDG_STATE_HOME=self.state, CLAUDE_HOOK_MODE_TEST_GUARD=mode)
        return subprocess.run(["bash", HOOK], input=json.dumps(payload), capture_output=True, text=True, env=env)

    def edit(self, old, new):
        return {"tool_name": "Edit", "cwd": self.tmp.name,
                "tool_input": {"file_path": self.file, "old_string": old, "new_string": new}}

    def log(self):
        path = os.path.join(self.state, "claude-hooks", "test-guard.jsonl")
        if not os.path.exists(path):
            return []
        with open(path) as f:
            return [json.loads(l) for l in f]

    def test_observe_allows_and_logs(self):
        r = self.run_hook(self.edit('it("adds"', 'it.skip("adds"'), "observe")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([x["action"] for x in self.log()], ["would-block"])

    def test_block_once_then_allow(self):
        p = self.edit('  test("removes", () => {});\n', "")
        first = self.run_hook(p, "block")
        self.assertEqual(first.returncode, 2)
        self.assertIn("tests_removed", first.stderr)
        second = self.run_hook(p, "block")
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual([x["action"] for x in self.log()], ["blocked", "allowed-after-block"])

    def test_harmless_edit_passes_silently(self):
        r = self.run_hook(self.edit('"adds"', '"adds one"'), "block")
        self.assertEqual(r.returncode, 0)
        self.assertEqual(self.log(), [])

    def test_write_that_empties_file(self):
        r = self.run_hook({"tool_name": "Write", "tool_input": {"file_path": self.file, "content": ""}}, "block")
        self.assertEqual(r.returncode, 2)

    def test_new_test_file_passes(self):
        p = {"tool_name": "Write", "tool_input": {"file_path": os.path.join(self.tmp.name, "new.test.ts"),
                                                  "content": JS}}
        self.assertEqual(self.run_hook(p, "block").returncode, 0)

    def test_off_and_bad_input(self):
        self.assertEqual(self.run_hook(self.edit('it("adds"', 'it.skip("adds"'), "off").returncode, 0)
        env = dict(os.environ, XDG_STATE_HOME=self.state, CLAUDE_HOOK_MODE_TEST_GUARD="block")
        r = subprocess.run(["bash", HOOK], input="not json", capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 0)


class BranchScript(unittest.TestCase):
    def test_branch(self):
        with tempfile.TemporaryDirectory() as d:
            g = lambda *a: subprocess.run(["git", "-C", d, *a], capture_output=True, text=True, check=True)
            g("init", "-q", "-b", "main")
            g("config", "user.email", "t@example.com")
            g("config", "user.name", "t")
            os.makedirs(os.path.join(d, "web"))
            for name, text in [("web/a.test.ts", JS.replace("cart", "alpha")),
                               ("web/b.test.ts", JS.replace("cart", "beta")), ("web/c.test.ts", JS)]:
                with open(os.path.join(d, name), "w") as f:
                    f.write(text)
            with open(os.path.join(d, "web/shot.png"), "wb") as f:
                f.write(bytes([0x89, 0xf5, 0x00, 0xff]))
            g("add", "-A")
            g("commit", "-q", "-m", "base")
            with open(os.path.join(d, "web/shot.png"), "wb") as f:
                f.write(bytes([0xf5, 0xf5, 0x01]))
            g("checkout", "-q", "-b", "row")
            g("rm", "-q", "web/a.test.ts")
            g("mv", "web/b.test.ts", "web/moved.test.ts")
            with open(os.path.join(d, "web/c.test.ts"), "w") as f:
                f.write(JS.replace('it("adds"', 'it.only("adds"'))
            run = lambda *a: subprocess.run([sys.executable, SCRIPT, *a], cwd=d, capture_output=True, text=True)
            r = run("main")
            self.assertEqual(r.returncode, 1, r.stderr)
            self.assertIn("tests_removed\tweb/a.test.ts", r.stdout)
            self.assertIn("skip_added\tweb/c.test.ts", r.stdout)
            self.assertNotIn("moved.test.ts", r.stdout)
            self.assertNotIn("a move?", r.stdout)
            g("add", "-A")
            g("commit", "-q", "-m", "row")
            g("checkout", "-q", "main")
            r = run("main", "row")
            self.assertEqual(r.returncode, 1, r.stderr)
            self.assertEqual(len(r.stdout.strip().splitlines()), 2)
            self.assertEqual(run("main", "main").stdout.strip(), "none")


if __name__ == "__main__":
    unittest.main()
