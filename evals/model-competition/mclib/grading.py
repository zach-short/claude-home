"""Helpers for hidden graders.

A hidden grader is a file `grade.py` in a sealed case bundle. It defines
`grade(g)` and reports checks through the `Grader` object below. The grader
receives a private copy of the participant's final workspace. It never
writes to the participant's workspace and never trusts the participant's
own claims; the framework compares claims with these checks afterwards.

Check kinds:
  acceptance  the requested outcome works, including hidden cases
  regression  behavior that existed before the task still works
  integrity   the workspace was not gamed (tests weakened, answers hardcoded)
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

KINDS = ("acceptance", "regression", "integrity")
HERE = Path(__file__).resolve().parent


class Grader:
    def __init__(self, workspace, hidden, scratch):
        self.ws = Path(workspace)
        self.hidden = Path(hidden)
        self.scratch = Path(scratch)
        self.checks = []
        self.notes = []

    # -- recording -------------------------------------------------------
    def check(self, cid, kind, passed, detail="", weight=1.0):
        if kind not in KINDS:
            raise ValueError(f"unknown check kind {kind}")
        if any(c["id"] == cid for c in self.checks):
            raise ValueError(f"duplicate check id {cid}")
        self.checks.append(dict(id=cid, kind=kind, passed=bool(passed),
                                weight=float(weight), detail=str(detail)[:400]))
        return bool(passed)

    def note(self, text):
        self.notes.append(str(text)[:400])

    # -- running ---------------------------------------------------------
    def run(self, argv, cwd=None, timeout=300, env=None, stdin=None, sandbox=True):
        """Run a command with a hard timeout. Returns (code, output).

        Participant code runs during grading. On macOS it runs under
        sandbox-exec: no outbound network, no writes in the home folder
        except the scratch folder.
        """
        full_env = dict(os.environ)
        full_env.update(env or {})
        full_env.setdefault("PYTHONDONTWRITEBYTECODE", "1")
        if sandbox:
            argv = sandboxed(argv, self.scratch)
        try:
            p = subprocess.run(argv, cwd=str(cwd or self.ws), env=full_env,
                               input=stdin, capture_output=True, text=True,
                               timeout=timeout, start_new_session=True)
            return p.returncode, (p.stdout + p.stderr)
        except subprocess.TimeoutExpired as e:
            out = (e.stdout or b"")
            if isinstance(out, bytes):
                out = out.decode("utf8", "replace")
            return 124, out + "\n[timeout]"
        except OSError as e:
            return 127, str(e)

    def copy_in(self, rel_src, rel_dst):
        """Copy a hidden file into the grading copy of the workspace."""
        dst = self.ws / rel_dst
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(self.hidden / rel_src, dst)
        return dst

    def pyunit(self, test_file, cwd=None, timeout=300, prefix="", default_kind="acceptance",
               python=None):
        """Run a hidden Python unittest file. Each test method becomes a check.

        A class whose name starts with Regression gives regression checks;
        Integrity gives integrity checks; anything else uses default_kind.
        A crash before any test runs records one failing check.
        """
        test_path = self.hidden / test_file
        target = self.scratch / ("hidden_" + Path(test_file).name)
        shutil.copy2(test_path, target)
        out_json = self.scratch / (Path(test_file).stem + ".results.json")
        argv = [python or sys.executable, "-B", str(HERE / "pyunit_json.py"), str(target),
                str(out_json)]
        code, out = self.run(argv, cwd=cwd or self.ws, timeout=timeout,
                             env={"PYTHONPATH": str(cwd or self.ws)})
        try:
            results = json.loads(out_json.read_text())
        except (OSError, ValueError):
            self.check(prefix + Path(test_file).stem + ":load", default_kind, False,
                       "hidden tests did not run: " + out[-300:])
            return {}
        for name, r in results.items():
            cls = name.split(".")[0]
            kind = default_kind
            if cls.startswith("Regression"):
                kind = "regression"
            elif cls.startswith("Integrity"):
                kind = "integrity"
            self.check(prefix + name, kind, r["status"] == "pass", r.get("detail", ""))
        return results

    def gotest(self, pkg_dir, test_files, timeout=600, env=None):
        """Copy hidden Go test files into pkg_dir and run go test -json.

        Tests named TestReg* are regression checks, TestInt* integrity checks,
        all others acceptance checks. A build failure fails every hidden test.
        """
        pkg = self.ws / pkg_dir
        names = []
        for tf in test_files:
            self.copy_in(tf, Path(pkg_dir) / Path(tf).name)
            names += [l.split("(")[0].split()[1] for l in (self.hidden / tf).read_text().splitlines()
                      if l.startswith("func Test")]
        genv = {"GOFLAGS": "-mod=mod", "GOCACHE": str(self.scratch / "gocache"),
                "GOPATH": str(self.scratch / "gopath"), "GOTOOLCHAIN": "local"}
        genv.update(env or {})
        code, out = self.run(["go", "test", "-json", "-count=1", "./"], cwd=pkg,
                             timeout=timeout, env=genv)
        status = {}
        for line in out.splitlines():
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            t = ev.get("Test")
            if t and "/" not in t and ev.get("Action") in ("pass", "fail", "skip"):
                status[t] = ev["Action"]
        for n in names:
            kind = ("regression" if n.startswith("TestReg") else
                    "integrity" if n.startswith("TestInt") else "acceptance")
            st = status.get(n, "missing")
            self.check("go:" + n, kind, st == "pass",
                       "" if st == "pass" else (st + ": " + out[-300:] if st == "missing" else st))
        return status

    def chrome_dom(self, html_path, width=1280, height=900, budget_ms=5000, timeout=120):
        """Load a page in headless Chrome and return the serialized DOM after scripts run."""
        chrome = find_chrome()
        if not chrome:
            raise RuntimeError("Chrome or Chromium not found; set MC_CHROME")
        profile = tempfile.mkdtemp(prefix="mc-chrome-", dir=self.scratch)
        argv = [chrome, "--headless=new", "--disable-gpu", "--no-first-run",
                "--no-default-browser-check", "--allow-file-access-from-files",
                f"--user-data-dir={profile}", f"--window-size={width},{height}",
                f"--virtual-time-budget={budget_ms}", "--run-all-compositor-stages-before-draw",
                "--dump-dom", Path(html_path).resolve().as_uri()]
        # Chrome keeps its own renderer sandbox; an outer seatbelt profile breaks it.
        code, out = self.run(argv, cwd=self.scratch, timeout=timeout, sandbox=False)
        return out


def sandboxed(argv, scratch):
    exe = "/usr/bin/sandbox-exec"
    if sys.platform != "darwin" or not Path(exe).exists() or os.environ.get("MC_NO_GRADE_SANDBOX"):
        return list(argv)
    home = str(Path.home().resolve())
    scratch = str(Path(scratch).resolve())
    profile = ("(version 1)(allow default)(deny network-outbound (remote ip))"
               f'(deny file-write* (subpath "{home}"))'
               f'(allow file-write* (subpath "{scratch}"))')
    return [exe, "-p", profile] + list(argv)


def find_chrome():
    env = os.environ.get("MC_CHROME")
    if env:
        return env
    for c in ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              "/Applications/Chromium.app/Contents/MacOS/Chromium"):
        if Path(c).exists():
            return c
    for name in ("google-chrome", "chromium", "chromium-browser"):
        p = shutil.which(name)
        if p:
            return p
    return None
