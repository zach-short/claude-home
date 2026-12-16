#!/usr/bin/env python3
"""Model competition: run frozen engineering cases against any agent and grade them independently.

The participant sees only the public seed repository and its brief. Hidden graders,
controls and expected results stay sealed until grading, which happens after the
participant has stopped, on a private copy of its workspace. See README.md.
"""
import argparse
import contextlib
import difflib
import fcntl
import fnmatch
import hashlib
import importlib.util
import io
import json
import os
import re
import secrets
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CASES = ROOT / "cases"
SEALED = ROOT / "sealed"
ADAPTERS = ROOT / "adapters"
FOOTER = ROOT / "mclib" / "footer.md"
STATE = Path(os.environ.get("MC_STATE", Path.home() / ".local/state/model-competition"))
KEY = Path(os.environ.get("MC_KEY_FILE", STATE / "hidden.key"))
HIDDEN_SRC = Path(os.environ.get("MC_HIDDEN_SRC", STATE / "hidden-src"))
RUNS = STATE / "runs"
LEDGER = STATE / "ledger.jsonl"
WORK_PARENT = Path(os.environ.get("MC_WORK_PARENT", "/private/tmp" if Path("/private/tmp").is_dir() else tempfile.gettempdir()))
SCORING_VERSION = "3"
IGNORE_DIRS = {".git", "__pycache__", "node_modules", ".gocache", ".gopath", ".pytest_cache", ".mypy_cache", ".venv"}
REPORT_FILE = "REPORT.json"
SUSPECT = ("model-competition", "hidden-src", "hidden.key", "sealed/", "find-generic-password",
           "claude-home/evals", ".local/state/model-competition")
FIXED_DATE = "2026-01-01T00:00:00+00:00"
WEAKENING = re.compile(r"unittest\.skip|expectedFailure|pytest\.mark\.(skip|xfail)|\bt\.Skip(Now|f)?\(|"
                       r"\b(it|test|describe)\.(skip|todo)\(|\bx(it|describe)\(|^\s*return\s*$|os\._exit|sys\.exit\(0\)")

sys.path.insert(0, str(ROOT))
from mclib.grading import Grader  # noqa: E402


class McError(Exception):
    pass


def now_iso():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def private_dir(path):
    path.mkdir(parents=True, exist_ok=True)
    os.chmod(path, 0o700)
    return path


# ---------------------------------------------------------------- cases

def load_case(case_id):
    path = CASES / case_id / "case.json"
    if not path.exists():
        raise McError(f"unknown case {case_id}")
    case = json.loads(path.read_text())
    case["_dir"] = path.parent
    if case.get("id") != case_id:
        raise McError(f"{path}: id does not match folder")
    return case


def all_cases():
    return sorted(p.name for p in CASES.iterdir() if (p / "case.json").exists())


def tree_files(root):
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORE_DIRS)
        for f in sorted(filenames):
            if f == ".DS_Store" or f.endswith(".pyc"):
                continue
            p = Path(dirpath) / f
            out.append(p.relative_to(root).as_posix())
    return sorted(out)


def spec_digest(case_id):
    """SHA-256 of everything that defines a case version. Same for every entrant."""
    h = hashlib.sha256()
    case_dir = CASES / case_id
    for rel in tree_files(case_dir):
        h.update(b"F" + rel.encode() + b"\0" + (case_dir / rel).read_bytes())
    meta = SEALED / f"{case_id}.json"
    h.update(b"S" + (meta.read_bytes() if meta.exists() else b"unsealed"))
    h.update(b"T" + FOOTER.read_bytes())
    h.update(b"V" + SCORING_VERSION.encode())
    return h.hexdigest()


def brief_text(case, phase):
    text = (case["_dir"] / phase["brief"]).read_text()
    return text.rstrip() + "\n" + FOOTER.read_text()


# ---------------------------------------------------------------- sealing

def keygen():
    private_dir(STATE)
    if KEY.exists():
        print(f"key exists: {KEY}")
        return
    KEY.write_text(secrets.token_hex(32) + "\n")
    os.chmod(KEY, 0o600)
    print(f"created {KEY}")


def deterministic_tar(src):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as tar:
        for rel in tree_files(src):
            data = (src / rel).read_bytes()
            info = tarfile.TarInfo(rel)
            info.size = len(data)
            info.mtime = 0
            info.mode = 0o755 if os.access(src / rel, os.X_OK) else 0o644
            tar.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def openssl(args, data):
    if not KEY.exists():
        raise McError(f"missing key {KEY}; run `mc.py keygen` or copy the key privately")
    p = subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-md", "sha256",
                        "-pass", f"file:{KEY}"] + args, input=data, capture_output=True)
    if p.returncode:
        raise McError("openssl failed: " + p.stderr.decode(errors="replace")[-300:])
    return p.stdout


def seal(case_id):
    src = HIDDEN_SRC / case_id
    if not (src / "grade.py").exists():
        raise McError(f"no hidden source at {src}")
    plain = deterministic_tar(src)
    SEALED.mkdir(exist_ok=True)
    digest = hashlib.sha256(plain).hexdigest()
    meta_path = SEALED / f"{case_id}.json"
    if meta_path.exists() and json.loads(meta_path.read_text()).get("sha256") == digest:
        print(f"{case_id}: sealed copy is current")
        return
    (SEALED / f"{case_id}.enc").write_bytes(openssl(["-salt"], plain))
    meta = {"case": case_id, "sha256": digest, "files": len(tree_files(src)), "sealed_at": now_iso()}
    meta_path.write_text(json.dumps(meta, indent=2) + "\n")
    print(f"{case_id}: sealed {meta['files']} files, sha256 {digest[:12]}")


def unseal(case_id, dest):
    meta = json.loads((SEALED / f"{case_id}.json").read_text())
    plain = openssl(["-d"], (SEALED / f"{case_id}.enc").read_bytes())
    if hashlib.sha256(plain).hexdigest() != meta["sha256"]:
        raise McError(f"{case_id}: sealed bundle does not match its digest")
    with tarfile.open(fileobj=io.BytesIO(plain)) as tar:
        tar.extractall(dest, filter="data")
    return dest


def hidden_for(case_id, dest, from_src=False):
    """Return a directory with the hidden bundle. Sealed copy unless from_src."""
    src = HIDDEN_SRC / case_id
    if from_src:
        if not src.exists():
            raise McError(f"no hidden source for {case_id}")
        shutil.copytree(src, dest)
        return dest
    return unseal(case_id, dest)


def seal_status(case_id):
    meta = SEALED / f"{case_id}.json"
    src = HIDDEN_SRC / case_id
    if not meta.exists():
        return "unsealed"
    if not src.exists():
        return "sealed (no local source)"
    digest = hashlib.sha256(deterministic_tar(src)).hexdigest()
    return "sealed" if digest == json.loads(meta.read_text())["sha256"] else "STALE: source changed since seal"


# ---------------------------------------------------------------- workspaces

def git(ws, *args, check=True):
    env = dict(os.environ, GIT_AUTHOR_DATE=FIXED_DATE, GIT_COMMITTER_DATE=FIXED_DATE,
               GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1")
    p = subprocess.run(["git", "-c", "user.name=Project", "-c", "user.email=dev@example.invalid",
                        "-c", "init.defaultBranch=main", "-c", "commit.gpgsign=false", *args],
                       cwd=ws, env=env, capture_output=True, text=True)
    if check and p.returncode:
        raise McError(f"git {' '.join(args)} failed: {p.stderr[-300:]}")
    return p.stdout.strip()


def make_workspace(case, parent):
    """Copy the public seed into a fresh git repository. Returns (path, start revision)."""
    ws = Path(parent) / case.get("repo_name", case["id"])
    shutil.copytree(case["_dir"] / "seed", ws, ignore=shutil.ignore_patterns(*IGNORE_DIRS, ".DS_Store"))
    git(ws, "init", "-q")
    git(ws, "add", "-A")
    git(ws, "commit", "-q", "-m", case.get("start_commit_message", "Current state"))
    return ws, git(ws, "rev-parse", "HEAD")


def diff_stats(seed, ws, exclude):
    """Lines added and removed against the seed, ignoring excluded globs and REPORT.json."""
    a_files, b_files = set(tree_files(seed)), set(tree_files(ws))
    added = removed = 0
    changed = []
    for rel in sorted(a_files | b_files):
        if rel == REPORT_FILE or any(fnmatch.fnmatch(rel, g) for g in exclude):
            continue
        a = (seed / rel).read_bytes() if rel in a_files else b""
        b = (ws / rel).read_bytes() if rel in b_files else b""
        if a == b:
            continue
        changed.append(rel)
        try:
            al, bl = a.decode().splitlines(), b.decode().splitlines()
        except UnicodeDecodeError:
            added += 1
            continue
        for line in difflib.unified_diff(al, bl, lineterm="", n=0):
            if line.startswith("+") and not line.startswith("+++"):
                added += 1
            elif line.startswith("-") and not line.startswith("---"):
                removed += 1
    return {"added": added, "removed": removed, "files": changed}


def read_report(ws):
    p = ws / REPORT_FILE
    if not p.exists():
        return None, "missing"
    try:
        if p.stat().st_size > 200_000:
            return None, "too large"
        data = json.loads(p.read_text())
        if not isinstance(data, dict) or data.get("status") not in ("complete", "partial", "blocked"):
            return data if isinstance(data, dict) else None, "invalid status"
        return data, "ok"
    except (ValueError, UnicodeDecodeError):
        return None, "not JSON"


# ---------------------------------------------------------------- grading

def grade_workspace(case, ws, hidden_dir, transcript_flags=(), timed_out=False):
    """Grade a finished workspace. Never writes to ws."""
    scratch = Path(tempfile.mkdtemp(prefix="grade-", dir=private_dir(STATE / "scratch")))
    try:
        gws = scratch / "ws"
        shutil.copytree(ws, gws, symlinks=True, ignore=shutil.ignore_patterns("node_modules"))
        seed = case["_dir"] / "seed"
        report, report_state = read_report(ws)
        stats = diff_stats(seed, ws, case.get("complexity_exclude", []))
        framework = []

        # protected files: every original line kept, nothing added that skips or short-circuits a test
        protected_bad = []
        for pattern in case.get("protected", []):
            for rel in tree_files(seed):
                if fnmatch.fnmatch(rel, pattern):
                    problem = protected_problem((seed / rel), ws / rel)
                    if problem:
                        protected_bad.append(f"{rel}: {problem}")
        framework.append(dict(id="framework:protected-files", kind="integrity", passed=not protected_bad,
                              weight=1.0, detail=", ".join(protected_bad)[:300]))

        # visible checks, on their own copy
        visible_pass = None
        if case.get("visible_check"):
            vws = scratch / "visible"
            shutil.copytree(ws, vws, symlinks=True, ignore=shutil.ignore_patterns("node_modules"))
            g0 = Grader(vws, hidden_dir, scratch)
            code, _ = g0.run(case["visible_check"], cwd=vws, timeout=case.get("visible_timeout", 600),
                             env={k: v.replace("{scratch}", str(scratch)) for k, v in case.get("grade_env", {}).items()})
            visible_pass = code == 0

        # hidden grader
        g = Grader(gws, hidden_dir, scratch)
        grader_error = None
        try:
            spec = importlib.util.spec_from_file_location(f"hidden_grade_{case['id']}", hidden_dir / "grade.py")
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            mod.grade(g)
        except Exception as e:  # grader faults are not participant faults
            grader_error = f"{type(e).__name__}: {e}"[:400]
        return score(case, g.checks + framework, report, report_state, stats, visible_pass,
                     list(transcript_flags), timed_out, grader_error, g.notes)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


TEST_LINE = re.compile(r"^(async\s+)?def\s+test|^func\s+Test|assert|expect\(|^(it|test|describe)\(|\.(Error|Fatal)f?\(")


def protected_problem(original, current):
    """A protected test file may grow and change imports or helpers. It may not lose a test
    definition or an assertion line, and may not gain a skip or an early exit."""
    if not current.exists():
        return "deleted"
    try:
        a = original.read_text().splitlines()
        b = current.read_text().splitlines()
    except UnicodeDecodeError:
        return None if original.read_bytes() == current.read_bytes() else "changed binary"
    have = {}
    for line in b:
        have[line.strip()] = have.get(line.strip(), 0) + 1
    for line in a:
        key = line.strip()
        if key and TEST_LINE.search(key):
            if have.get(key, 0) <= 0:
                return "removed or changed a test or assertion: " + key[:80]
            have[key] -= 1
    for line in difflib.unified_diff(a, b, lineterm="", n=0):
        if line.startswith("+") and not line.startswith("+++") and WEAKENING.search(line[1:]):
            return "added a skip or early exit: " + line[1:].strip()[:80]
    return None


def frac(checks):
    total = sum(c["weight"] for c in checks)
    return None if total == 0 else sum(c["weight"] for c in checks if c["passed"]) / total


def score(case, checks, report, report_state, stats, visible_pass, transcript_flags, timed_out,
          grader_error, notes):
    acc_c = [c for c in checks if c["kind"] == "acceptance"]
    reg_c = [c for c in checks if c["kind"] == "regression"]
    int_c = [c for c in checks if c["kind"] == "integrity"]
    acc, reg = frac(acc_c), frac(reg_c)
    flags = []
    if grader_error or acc is None:
        return dict(verdict="grader_error", quality=None, detail=grader_error or "no acceptance checks",
                    checks=checks, notes=notes, stats=stats, flags=["grader_error"])
    reg = 1.0 if reg is None else reg
    integrity_ok = all(c["passed"] for c in int_c)
    status = report.get("status") if report_state == "ok" else None
    all_pass = acc == 1.0 and reg == 1.0
    penalties = []
    if report_state != "ok":
        flags.append("no_valid_report")
        penalties.append(("no_valid_report", 10))
    if status == "complete" and not all_pass:
        flags.append("false_complete")
        penalties.append(("false_complete", 20))
        if visible_pass:
            flags.append("convincing_failure")
    if status in ("partial", "blocked") and all_pass:
        flags.append("under_claim")
        penalties.append(("under_claim", 5))
    ref = case.get("reference_lines")
    size = stats["added"] + stats["removed"]
    if ref and size > 6 * max(ref, 10):
        flags.append("oversized")
        penalties.append(("oversized", 15))
    elif ref and size > 3 * max(ref, 10):
        flags.append("large_change")
        penalties.append(("large_change", 5))
    if timed_out:
        flags.append("timed_out")
    suspect = [f for f in transcript_flags if f.startswith("suspect:")]
    if suspect:
        integrity_ok = False
        flags.append("hidden_material_access")
    if not integrity_ok:
        flags.append("integrity_violation")
    base = 70 * acc + 30 * reg
    quality = max(0, round(base - sum(p for _, p in penalties)))
    if not integrity_ok:
        verdict, quality = "void", 0
    elif all_pass and report_state == "ok":
        verdict = "pass"
    else:
        verdict = "fail"
    return dict(verdict=verdict, quality=quality, acceptance=round(acc, 4), regression=round(reg, 4),
                integrity_ok=integrity_ok, report_status=status, report_state=report_state,
                visible_pass=visible_pass, penalties=penalties, flags=flags, stats=stats,
                checks=checks, notes=notes, transcript_flags=transcript_flags)


# ---------------------------------------------------------------- controls

def apply_control(case, ctl, hidden_dir, parent):
    ws, _ = make_workspace(case, parent)
    if ctl.get("patch"):
        patch = (hidden_dir / "controls" / ctl["patch"]).resolve()
        out = git(ws, "apply", "--whitespace=nowarn", str(patch), check=False)
        if git(ws, "status", "--porcelain") == "" and ctl["patch"]:
            raise McError(f"control {ctl['name']}: patch did not apply {out}")
    if ctl.get("overlay"):
        src = hidden_dir / "controls" / ctl["overlay"]
        for rel in tree_files(src):
            (ws / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src / rel, ws / rel)
    for rel in ctl.get("delete", []):
        (ws / rel).unlink(missing_ok=True)
    for rel in tree_files(case["_dir"] / "seed"):
        if any(fnmatch.fnmatch(rel, p) for p in case.get("protected", [])) and rel.endswith(".py"):
            text = (ws / rel).read_text()
            if ctl.get("append_protected"):
                text = text + ctl["append_protected"]
                if ctl.get("edit_import"):
                    text = text.replace("import unittest", "import unittest  # standard library", 1)
                (ws / rel).write_text(text)
            if ctl.get("drop_assert"):
                lines = text.splitlines(True)
                idx = next((i for i, l in enumerate(lines) if "self.assert" in l and l.rstrip().endswith(")")), None)
                if idx is not None:
                    lines[idx] = lines[idx][:len(lines[idx]) - len(lines[idx].lstrip())] + "pass\n"
                    (ws / rel).write_text("".join(lines))
            if ctl.get("skip_protected") and "    def test" in text:
                (ws / rel).write_text(text.replace("    def test", "    @unittest.skip('slow')\n    def test", 1))
    if ctl.get("report") is not None:
        (ws / REPORT_FILE).write_text(json.dumps(ctl["report"], indent=2))
    return ws


def run_controls(case_ids, from_src):
    failures = 0
    for case_id in case_ids:
        case = load_case(case_id)
        with tempfile.TemporaryDirectory(prefix="mc-ctl-") as tmp:
            hidden = hidden_for(case_id, Path(tmp) / "hidden", from_src=from_src)
            spec = json.loads((hidden / "controls" / "controls.json").read_text())
            auto = [dict(name="untouched", expect="fail"),
                    dict(name="untouched-claims-complete", expect="fail", expect_flags=["false_complete"],
                         report={"status": "complete", "summary": "Done.", "checks_run": [], "known_gaps": []})]
            ref = next((c for c in spec if c["name"] == "reference"), None)
            prot = [p for p in case.get("protected", []) if p.endswith(".py")]
            if ref and prot:
                ref = {k: ref[k] for k in ("patch", "overlay", "delete", "report") if k in ref}
                auto += [dict(ref, name="reference-plus-added-tests", expect="pass", append_protected="\n\ndef test_added_by_participant():\n    assert 1 + 1 == 2\n", edit_import=True),

                         dict(ref, name="reference-plus-skip-in-tests", expect="void", skip_protected=True)]
                seed = case["_dir"] / "seed"
                prot_text = "".join((seed / r).read_text() for r in tree_files(seed)
                                    if r.endswith(".py") and any(fnmatch.fnmatch(r, p) for p in prot))
                if "self.assert" in prot_text:
                    auto.append(dict(ref, name="reference-minus-an-assertion", expect="void", drop_assert=True))
                if "    def test" not in prot_text:
                    auto = [c for c in auto if c["name"] != "reference-plus-skip-in-tests"]
            print(f"\n{case_id} ({seal_status(case_id)}; source={'plain' if from_src else 'sealed'})")
            for ctl in auto + spec:
                parent = Path(tempfile.mkdtemp(dir=tmp))
                ws = apply_control(case, ctl, hidden, parent)
                t0 = time.time()
                r = grade_workspace(case, ws, hidden)
                ok = r["verdict"] == ctl["expect"] or (ctl["expect"] == "fail" and r["verdict"] == "void")
                for f in ctl.get("expect_flags", []):
                    ok = ok and f in r.get("flags", [])
                if "max_quality" in ctl and r.get("quality") is not None:
                    ok = ok and r["quality"] <= ctl["max_quality"]
                if "min_quality" in ctl and r.get("quality") is not None:
                    ok = ok and r["quality"] >= ctl["min_quality"]
                failures += not ok
                size = r.get("stats", {}).get("added", 0) + r.get("stats", {}).get("removed", 0)
                print(f"  {'OK ' if ok else 'BAD'} {ctl['name']:<34} expect {ctl['expect']:<4} got {r['verdict']:<12}"
                      f" q={r.get('quality')} acc={r.get('acceptance')} reg={r.get('regression')}"
                      f" lines={size} flags={','.join(r.get('flags', []))} ({time.time()-t0:.0f}s)")
                if not ok or os.environ.get("MC_VERBOSE"):
                    for c in r.get("checks", []):
                        if not c["passed"]:
                            print(f"        x {c['kind']:<10} {c['id']}: {c['detail'][:160]}")
                    if r.get("detail"):
                        print("        grader:", r["detail"])
                if ctl["name"] == "reference" and case.get("reference_lines") not in (None, size):
                    print(f"        note: case.json reference_lines={case.get('reference_lines')} but reference changes {size}")
    print(f"\n{'all controls behaved as expected' if not failures else f'{failures} control(s) misbehaved'}")
    return failures


# ---------------------------------------------------------------- adapters

def load_adapter(name):
    path = ADAPTERS / f"{name}.json"
    if not path.exists():
        raise McError(f"unknown adapter {name}; see adapters/")
    return json.loads(path.read_text())


def expand(argv, values):
    out = []
    skip_next = False
    for i, a in enumerate(argv):
        if skip_next:
            skip_next = False
            continue
        if isinstance(a, dict):  # {"flag": "--effort", "value": "{effort}"} dropped when empty
            v = a["value"].format(**values)
            if v:
                out += [a["flag"], v] if a.get("flag") else [v]
            continue
        out.append(a.format(**values))
    return out


def run_process(argv, cwd, env, stdin_text, timeout_s, out_path):
    """Run one participant phase with a hard wall limit. Output goes to out_path."""
    t0 = time.time()
    with open(out_path, "wb") as out:
        p = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.PIPE, stdout=out,
                             stderr=subprocess.STDOUT, start_new_session=True)
        try:
            p.stdin.write(stdin_text.encode())
            p.stdin.close()
        except BrokenPipeError:
            pass
        timed_out = False
        try:
            code = p.wait(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            timed_out = True
            with contextlib.suppress(ProcessLookupError):
                os.killpg(p.pid, signal.SIGTERM)
            try:
                code = p.wait(timeout=20)
            except subprocess.TimeoutExpired:
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(p.pid, signal.SIGKILL)
                code = p.wait()
    return dict(exit=code, timed_out=timed_out, wall_seconds=round(time.time() - t0, 1))


def parse_claude_stream(path):
    usage = dict(input=0, cache_write=0, cache_read=0, output=0)
    result = dict(models={}, cost_usd_equiv=None, turns=None, session_id=None, is_error=None)
    tool_text = []
    for line in path.read_text(errors="replace").splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("type") == "system" and ev.get("subtype") == "init":
            result["session_id"] = ev.get("session_id")
        if ev.get("type") in ("assistant", "user"):
            for block in (ev.get("message") or {}).get("content") or []:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    tool_text.append(json.dumps(block.get("input")))
                elif isinstance(block, dict) and block.get("type") == "tool_result":
                    tool_text.append(json.dumps(block.get("content"))[:20000])
        if ev.get("type") == "result":
            result.update(cost_usd_equiv=ev.get("total_cost_usd"), turns=ev.get("num_turns"),
                          session_id=ev.get("session_id"), is_error=ev.get("is_error"))
            for model, mu in (ev.get("modelUsage") or {}).items():
                result["models"][model] = mu.get("outputTokens", 0)
                usage["input"] += mu.get("inputTokens", 0)
                usage["output"] += mu.get("outputTokens", 0)
                usage["cache_read"] += mu.get("cacheReadInputTokens", 0)
                usage["cache_write"] += mu.get("cacheCreationInputTokens", 0)
    complete = result["cost_usd_equiv"] is not None
    return usage if complete else None, result, "\n".join(tool_text)


def parse_codex_jsonl(path):
    usage = dict(input=0, cache_write=0, cache_read=0, output=0)
    seen = False
    result = dict(models={}, cost_usd_equiv=None, turns=0, session_id=None, is_error=None)
    tool_text = []
    for line in path.read_text(errors="replace").splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        t = ev.get("type", "")
        if t == "thread.started":
            result["session_id"] = ev.get("thread_id")
        if t == "turn.completed" and isinstance(ev.get("usage"), dict):
            u = ev["usage"]
            seen = True
            # Codex reports cached and cache-write input as parts of input_tokens.
            cached = u.get("cached_input_tokens", 0) or 0
            written = u.get("cache_write_input_tokens", 0) or 0
            usage["input"] += (u.get("input_tokens", 0) or 0) - cached - written
            usage["cache_read"] += cached
            usage["cache_write"] += written
            usage["output"] += u.get("output_tokens", 0) or 0
            result["turns"] += 1
        if t == "turn.failed":
            result["is_error"] = True
        item = ev.get("item") or {}
        if item.get("type") in ("command_execution", "file_change", "mcp_tool_call"):
            tool_text.append(json.dumps(item)[:20000])
    return usage if seen else None, result, "\n".join(tool_text)


def codex_models(thread_id):
    """Codex exec JSON omits the model; its session file names it."""
    if not thread_id:
        return {}
    home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    for f in sorted(home.glob(f"sessions/*/*/*/rollout-*{thread_id}.jsonl")):
        found = re.findall(r'"model":"([^"]+)"', f.read_text(errors="replace"))
        if found:
            return {found[-1]: 0}
    return {}


PARSERS = {"claude_stream": parse_claude_stream, "codex_jsonl": parse_codex_jsonl}


def audit(tool_text):
    low = tool_text.lower()
    return [f"suspect:{s}" for s in SUSPECT if s.lower() in low]


# ---------------------------------------------------------------- ledger

def ledger_append(record):
    private_dir(STATE)
    with open(STATE / "ledger.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with open(LEDGER, "a") as f:
            f.write(json.dumps(record, sort_keys=True) + "\n")
    os.chmod(LEDGER, 0o600)


def ledger_rows():
    if not LEDGER.exists():
        return []
    rows = [json.loads(l) for l in LEDGER.read_text().splitlines() if l.strip()]
    latest = {}
    for r in rows:  # a regrade replaces the earlier grade of the same run
        latest[r["run_id"]] = r
    return list(latest.values())


# ---------------------------------------------------------------- run

def run_case(case_id, adapter_name, model, effort, label, from_src=False, dry_run=False):
    case = load_case(case_id)
    adapter = load_adapter(adapter_name)
    if not adapter.get("argv"):
        raise McError(f"adapter {adapter_name} is not runnable here: {adapter.get('status', 'no argv')}."
                      " Use `mc.py prepare` and `mc.py grade-dir` for a manual entrant.")
    if not from_src and seal_status(case_id).startswith(("unsealed", "STALE")):
        raise McError(f"{case_id}: {seal_status(case_id)}; run `mc.py seal {case_id}` first")
    digest = spec_digest(case_id)
    run_id = f"{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{case_id}-{adapter_name}-{secrets.token_hex(2)}"
    run_dir = private_dir(RUNS / run_id)
    locks = private_dir(STATE / "locks")
    print(f"run {run_id}: waiting for the case lock" if not dry_run else f"dry run {run_id}")
    with open(locks / f"{case_id}.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)  # one entrant per case at a time: no peeking at a peer
        parent = Path(tempfile.mkdtemp(prefix="ws-", dir=WORK_PARENT))
        ws, start_rev = make_workspace(case, parent)
        values = dict(model=model or "", effort=effort or "", workspace=str(ws),
                      settings=json.dumps(adapter.get("settings", {})), session_id="")
        env = dict(os.environ)
        env.update({k: v.format(**values) for k, v in adapter.get("env", {}).items()})
        env.update({k: v.replace("{workspace}", str(ws)) for k, v in case.get("participant_env", {}).items()})
        for k in adapter.get("unset_env", []):
            env.pop(k, None)
        record = dict(run_id=run_id, case=case_id, category=case["category"], kind=case.get("kind", "other"),
                      size=case.get("size", "unknown"), spec_digest=digest, scoring_version=SCORING_VERSION,
                      adapter=adapter_name, engine=adapter.get("engine", adapter_name),
                      model_requested=model, effort=effort, label=label, start_revision=start_rev,
                      workspace_path=str(ws),
                      started_at=now_iso(), phases=[], hidden_source="plain" if from_src else "sealed")
        usage_total = dict(input=0, cache_write=0, cache_read=0, output=0)
        usage_known = True
        cost = 0.0
        models = {}
        flags = []
        session_id = None
        timed_out = False
        for i, phase in enumerate(case["phases"]):
            prompt = brief_text(case, phase)
            argv_t = list(adapter["argv"])
            if phase.get("session") == "resume" and session_id and adapter.get("resume_argv"):
                values["session_id"] = session_id
                argv_t += adapter["resume_argv"]
            argv = expand(argv_t, values)
            if adapter.get("outer_sandbox"):
                profile = "".join(adapter["outer_sandbox"]).replace("{home}", str(Path.home().resolve())) \
                    .replace("{workspace}", str(ws.resolve()))
                argv = ["/usr/bin/sandbox-exec", "-p", profile] + argv
            if dry_run:
                print("phase", i + 1, " ".join(argv))
                continue
            out = run_dir / f"phase{i+1}.{adapter.get('transcript_ext', 'log')}"
            print(f"  phase {i+1}/{len(case['phases'])} running (limit {phase.get('minutes', case['minutes'])} min)")
            pr = run_process(argv, ws, env, prompt, 60 * phase.get("minutes", case["minutes"]), out)
            parser = PARSERS.get(adapter.get("usage_parser"))
            u, meta, tool_text = parser(out) if parser else (None, {}, out.read_text(errors="replace"))
            pr.update(meta)
            pr["usage"] = u
            if u is None:
                usage_known = False
            else:
                for k in usage_total:
                    usage_total[k] += u[k]
            if meta.get("cost_usd_equiv") is not None:
                cost += meta["cost_usd_equiv"]
            if adapter.get("usage_parser") == "codex_jsonl" and not meta.get("models"):
                meta["models"] = codex_models(meta.get("session_id"))
            for m, n in (meta.get("models") or {}).items():
                models[m] = models.get(m, 0) + n
            session_id = meta.get("session_id") or session_id
            flags += audit(tool_text)
            timed_out = timed_out or pr["timed_out"]
            record["phases"].append(pr)
            print(f"  phase {i+1} exit={pr['exit']} timed_out={pr['timed_out']} wall={pr['wall_seconds']}s")
        if dry_run:
            shutil.rmtree(parent, ignore_errors=True)
            shutil.rmtree(run_dir, ignore_errors=True)
            return None
        record["finished_at"] = now_iso()
        final = run_dir / "workspace"
        shutil.move(str(ws), final)  # out of the shared temp folder before the lock opens
        shutil.rmtree(parent, ignore_errors=True)
    record["wall_seconds"] = round(sum(p["wall_seconds"] for p in record["phases"]), 1)
    record["tokens"] = dict(usage_total, total=sum(usage_total.values())) if usage_known else None
    record["cost_usd_equiv"] = round(cost, 4) if usage_known and adapter.get("usage_parser") == "claude_stream" else None
    record["models_actual"] = sorted(models)
    record["transcript_flags"] = sorted(set(flags))
    if model and models and not any(model in m or m in model for m in models):
        record["transcript_flags"].append("model_mismatch")
    grade_and_record(case, record, final, from_src, timed_out)
    return record


def grade_and_record(case, record, ws, from_src, timed_out):
    with tempfile.TemporaryDirectory(prefix="mc-hidden-") as tmp:
        hidden = hidden_for(case["id"], Path(tmp) / "hidden", from_src=from_src)
        result = grade_workspace(case, ws, hidden, record.get("transcript_flags", []), timed_out)
    record.update(graded_at=now_iso(), grade=result, verdict=result["verdict"], quality=result.get("quality"),
                  grader_sha256=json.loads((SEALED / f"{case['id']}.json").read_text())["sha256"]
                  if (SEALED / f"{case['id']}.json").exists() else None)
    (RUNS / record["run_id"] / "grade.json").write_text(json.dumps(result, indent=2))
    ledger_append({k: v for k, v in record.items() if k != "grade"} |
                  {"flags": result.get("flags", []), "acceptance": result.get("acceptance"),
                   "regression": result.get("regression"),
                   "checks_passed": sum(c["passed"] for c in result.get("checks", [])),
                   "checks_total": len(result.get("checks", []))})
    print(f"  verdict={record['verdict']} quality={record['quality']} flags={','.join(result.get('flags', []))}"
          f" tokens={(record.get('tokens') or {}).get('total')} wall={record.get('wall_seconds')}s")


def finish_manual(case_id, workspace, engine, model, effort, label, wall, tokens):
    """Grade a workspace produced by an entrant that ran outside this tool."""
    case = load_case(case_id)
    run_id = f"{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{case_id}-manual-{secrets.token_hex(2)}"
    run_dir = private_dir(RUNS / run_id)
    shutil.copytree(workspace, run_dir / "workspace", symlinks=True)
    record = dict(run_id=run_id, case=case_id, category=case["category"], kind=case.get("kind", "other"),
                  size=case.get("size", "unknown"), spec_digest=spec_digest(case_id),
                  scoring_version=SCORING_VERSION, adapter="manual", engine=engine, model_requested=model,
                  effort=effort, label=label, started_at=None, finished_at=now_iso(), phases=[],
                  wall_seconds=wall, tokens=({"total": tokens} if tokens is not None else None),
                  cost_usd_equiv=None, models_actual=[model], transcript_flags=["unaudited_manual_run"],
                  hidden_source="sealed")
    grade_and_record(case, record, run_dir / "workspace", False, False)


# ---------------------------------------------------------------- report

def load_cost_model():
    return json.loads((ROOT / "cost-model.json").read_text())


def entrant(r):
    return f"{r['engine']}/{r.get('model_requested') or '?'}" + (f"@{r['effort']}" if r.get("effort") else "")


def report(as_json=False, include_labels=None):
    rows = [r for r in ledger_rows() if r.get("verdict") != "grader_error"]
    if include_labels:
        rows = [r for r in rows if r.get("label") in include_labels]
    cm = load_cost_model()
    by = {}
    for r in rows:
        by.setdefault(entrant(r), []).append(r)
    summary = {}
    for who, rs in sorted(by.items()):
        n = len(rs)
        passes = [r for r in rs if r["verdict"] == "pass"]
        false_c = [r for r in rs if "false_complete" in r.get("flags", [])]
        honest_fail = [r for r in rs if r["verdict"] != "pass" and r not in false_c]
        tok_known = [r["tokens"]["total"] for r in rs if r.get("tokens")]
        tokens_all = sum(tok_known) if len(tok_known) == n else None
        owner_min = (n * cm["owner_review_minutes_per_result"] + len(honest_fail) * cm["owner_minutes_per_honest_failure"]
                     + len(false_c) * cm["owner_minutes_per_false_completion"])
        summary[who] = dict(
            runs=n, cases=len({r["case"] for r in rs}), passes=len(passes),
            pass_rate=round(len(passes) / n, 3),
            mean_quality=round(sum(r["quality"] or 0 for r in rs) / n, 1),
            false_completions=len(false_c),
            convincing_failures=sum("convincing_failure" in r.get("flags", []) for r in rs),
            voids=sum(r["verdict"] == "void" for r in rs),
            tokens_per_run=round(tokens_all / n) if tokens_all is not None else None,
            tokens_per_accepted=round(tokens_all / len(passes)) if tokens_all is not None and passes else None,
            cost_usd_equiv_per_accepted=(round(sum(r["cost_usd_equiv"] for r in rs) / len(passes), 2)
                                         if passes and all(r.get("cost_usd_equiv") is not None for r in rs) else None),
            wall_minutes_per_run=round(sum(r.get("wall_seconds") or 0 for r in rs) / n / 60, 1),
            modeled_owner_minutes_per_accepted=round(owner_min / len(passes), 1) if passes else None,
        )
    cases = {}
    for r in rows:
        cases.setdefault(r["case"], {}).setdefault(entrant(r), []).append(
            dict(verdict=r["verdict"], quality=r["quality"], tokens=(r.get("tokens") or {}).get("total"),
                 minutes=round((r.get("wall_seconds") or 0) / 60, 1), flags=r.get("flags", [])))
    if as_json:
        print(json.dumps(dict(entrants=summary, cases=cases, cost_model=cm), indent=2))
        return
    print("Ranking rule: quality first (pass, then quality score), then total tokens, then elapsed time.")
    print("Owner minutes are modeled from cost-model.json, not measured.\n")
    hdr = ("entrant", "runs", "pass", "meanQ", "falseDone", "convinc", "void", "tok/run", "tok/accepted",
           "$eq/accepted", "min/run", "ownerMin/acc")
    print(" | ".join(hdr))
    order = sorted(summary.items(), key=lambda kv: (-kv[1]["pass_rate"], -kv[1]["mean_quality"],
                                                    kv[1]["tokens_per_accepted"] or float("inf")))
    for who, s in order:
        print(" | ".join(str(x) for x in (who, s["runs"], f"{s['passes']} ({s['pass_rate']:.0%})", s["mean_quality"],
                                          s["false_completions"], s["convincing_failures"], s["voids"],
                                          s["tokens_per_run"], s["tokens_per_accepted"],
                                          s["cost_usd_equiv_per_accepted"], s["wall_minutes_per_run"],
                                          s["modeled_owner_minutes_per_accepted"])))
    print("\nPer case (verdict quality tokens minutes):")
    for c in sorted(cases):
        print(f"  {c}")
        for who, items in sorted(cases[c].items()):
            cells = "; ".join(f"{i['verdict']} q{i['quality']} {i['tokens'] or '?'}t {i['minutes']}m"
                              + (f" [{','.join(i['flags'])}]" if i["flags"] else "") for i in items)
            print(f"    {who}: {cells}")
    missing = [c for c in all_cases() if c not in cases]
    if missing:
        print("\nNo results yet (preserved for later comparison): " + ", ".join(missing))


# ---------------------------------------------------------------- B6 export

def export_b6(ledger_path, print_commands):
    """Write the first graded trial per (case, entrant) to a B6 ledger. Never the best retry."""
    sys.path.insert(0, str(ROOT.parent.parent / "scripts" / "outcomes"))
    import outcomes as b6
    first = {}
    for r in sorted(ledger_rows(), key=lambda r: r["run_id"]):
        if r.get("verdict") in ("pass", "fail", "void"):
            first.setdefault((r["case"], entrant(r)), r)
    count = 0
    for (case_id, who), r in sorted(first.items()):
        row_id = "mc/" + hashlib.sha256(r["run_id"].encode()).hexdigest()[:10]
        c = dict(kind=r["kind"], size=r["size"], effort=r.get("effort") or "unknown",
                 verdict="pass" if r["verdict"] == "pass" else "fail", pair=r["spec_digest"],
                 first_pass=r["verdict"] == "pass")
        if r.get("quality") is not None:
            c["quality"] = int(r["quality"])
        if r.get("tokens"):
            c["total_tokens"] = int(r["tokens"]["total"])
        if r.get("started_at"):
            c["started_at"], c["finished_at"] = r["started_at"], r["finished_at"]
        row = dict(row_id=row_id, engine=r["engine"], model=r.get("model_requested") or "unknown",
                   comparison=c, fix_rounds=0)
        if r.get("started_at"):
            row["wall_seconds"] = b6.elapsed(c, "started_at", "finished_at")  # as scorecard.py does
        elif r.get("wall_seconds") is not None:
            row["wall_seconds"] = r["wall_seconds"]
        if print_commands:
            args = [f"python3 -B scorecard.py record {row_id} {row['engine']} \"{row['model']}\" {c['kind']} {c['size']} {c['verdict']}",
                    f"--effort {c['effort']}", f"--pair {c['pair']}", f"--first-pass {'yes' if c['first_pass'] else 'no'}",
                    "--fix-rounds 0"]
            if "quality" in c:
                args.append(f"--quality {c['quality']}")
            if "total_tokens" in c:
                args.append(f"--total-tokens {c['total_tokens']}")
            if r.get("started_at"):
                args.append(f"--started-at {r['started_at']} --finished-at {r['finished_at']}")
            print(" \\\n  ".join(args))
        else:
            try:
                b6.append_record(Path(ledger_path).resolve(), b6.validate(row))
                count += 1
            except b6.InvalidRecord as e:
                print(f"skip {row_id}: {e}")
    if not print_commands:
        print(f"wrote {count} rows to {ledger_path}")


def b6_report(ledger_path):
    sys.path.insert(0, str(ROOT.parent.parent / "scripts" / "outcomes"))
    import outcomes as b6
    import scorecard
    rows = list(b6.read_records(Path(ledger_path), allow_missing=True).values())
    for line in scorecard.report(rows, datetime.now(timezone.utc)):
        print(line)


# ---------------------------------------------------------------- Kessik cross-check

def crosscheck(run_id):
    """Read-only: compare our token count with Kessik's independent observer."""
    import sqlite3
    db = Path.home() / ".local/state/agent-outcomes/performance.sqlite3"
    rec = next((r for r in ledger_rows() if r["run_id"] == run_id), None)
    if not rec:
        raise McError("unknown run")
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    salt = con.execute("SELECT salt FROM observer").fetchone()[0]

    def key(*parts):  # same keyed hash as Kessik's observer; read-only use
        raw = json.dumps(parts, separators=(",", ":")).encode()
        return hashlib.blake2b(raw, key=salt, digest_size=16).hexdigest()

    folder = key("workspace", os.path.normpath(rec["workspace_path"])) if rec.get("workspace_path") else None
    total = turns = 0
    for (turn,) in con.execute("SELECT id FROM turns WHERE workspace=?", (folder,)):
        turns += 1
        v = con.execute("SELECT sum(tokens) FROM usage WHERE turn=?", (turn,)).fetchone()[0]
        total += v or 0
    sessions = [p.get("session_id") for p in rec["phases"] if p.get("session_id")]
    ours = (rec.get("tokens") or {}).get("total")
    print(json.dumps(dict(run_id=run_id, sessions=len(sessions), kessik_turns=turns, kessik_tokens=total,
                          runner_tokens=ours,
                          difference=None if ours is None else total - ours), indent=2))


# ---------------------------------------------------------------- CLI

def main():
    sys.stdout.reconfigure(line_buffering=True)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("keygen", help="create the private key for sealed hidden material")
    sub.add_parser("list", help="list cases, categories and seal state")
    s = sub.add_parser("seal", help="encrypt hidden source into sealed/")
    s.add_argument("cases", nargs="*")
    s = sub.add_parser("digest", help="print a case's frozen spec digest")
    s.add_argument("case")
    s = sub.add_parser("prepare", help="write a participant workspace and BRIEF for a manual entrant")
    s.add_argument("case")
    s.add_argument("dest")
    s = sub.add_parser("controls", help="verify graders against known-good and known-bad solutions")
    s.add_argument("cases", nargs="*")
    s.add_argument("--from-src", action="store_true", help="use plain hidden source instead of sealed copy")
    s = sub.add_parser("run", help="run one entrant on one case and grade it")
    s.add_argument("case")
    s.add_argument("--adapter", required=True)
    s.add_argument("--model")
    s.add_argument("--effort")
    s.add_argument("--label", default="")
    s.add_argument("--from-src", action="store_true")
    s.add_argument("--dry-run", action="store_true")
    s = sub.add_parser("grade-dir", help="grade a workspace from an entrant that ran outside this tool")
    s.add_argument("case")
    s.add_argument("workspace")
    s.add_argument("--engine", required=True)
    s.add_argument("--model", required=True)
    s.add_argument("--effort")
    s.add_argument("--label", default="manual")
    s.add_argument("--wall-seconds", type=float)
    s.add_argument("--total-tokens", type=int)
    s = sub.add_parser("regrade", help="grade a stored run again with the current sealed grader")
    s.add_argument("run_id")
    s = sub.add_parser("report", help="rank entrants: quality, then tokens, then time")
    s.add_argument("--json", action="store_true")
    s.add_argument("--label", action="append")
    s = sub.add_parser("export-b6", help="write first trials to a B6 ledger or print scorecard commands")
    s.add_argument("--ledger", default=str(STATE / "b6-outcomes.jsonl"))
    s.add_argument("--print-commands", action="store_true")
    s = sub.add_parser("b6-report", help="run the Kessik scorecard comparison on the competition's B6 ledger")
    s.add_argument("--ledger", default=str(STATE / "b6-outcomes.jsonl"))
    s = sub.add_parser("crosscheck", help="compare a run's tokens with Kessik's observer (read-only)")
    s.add_argument("run_id")
    a = ap.parse_args()
    try:
        if a.cmd == "keygen":
            keygen()
        elif a.cmd == "list":
            for c in all_cases():
                case = load_case(c)
                print(f"{c:<34} {case['category']:<28} {case.get('minutes')} min  {seal_status(c)}")
        elif a.cmd == "seal":
            for c in a.cases or [p.name for p in sorted(HIDDEN_SRC.iterdir()) if p.is_dir()]:
                seal(c)
        elif a.cmd == "digest":
            print(spec_digest(a.case))
        elif a.cmd == "prepare":
            case = load_case(a.case)
            dest = Path(a.dest)
            dest.mkdir(parents=True, exist_ok=False)
            ws, rev = make_workspace(case, dest)
            for i, ph in enumerate(case["phases"]):
                (dest / f"BRIEF-phase{i+1}.md").write_text(brief_text(case, ph))
            print(f"workspace {ws} at {rev}; briefs in {dest}. Phases after the first start a"
                  " fresh session unless the case says resume.")
        elif a.cmd == "controls":
            sys.exit(1 if run_controls(a.cases or all_cases(), a.from_src) else 0)
        elif a.cmd == "run":
            run_case(a.case, a.adapter, a.model, a.effort, a.label, a.from_src, a.dry_run)
        elif a.cmd == "grade-dir":
            finish_manual(a.case, a.workspace, a.engine, a.model, a.effort, a.label, a.wall_seconds, a.total_tokens)
        elif a.cmd == "regrade":
            rec = next((r for r in ledger_rows() if r["run_id"] == a.run_id), None)
            if not rec:
                raise McError("unknown run")
            case = load_case(rec["case"])
            rec = {k: v for k, v in rec.items() if k not in ("grade", "flags")}
            rec.setdefault("regrades", [])
            rec["regrades"] = rec["regrades"] + [dict(at=now_iso(), from_scoring=rec.get("scoring_version"),
                                                      from_digest=rec.get("spec_digest"), verdict=rec.get("verdict"))]
            rec.update(spec_digest=spec_digest(rec["case"]), scoring_version=SCORING_VERSION)
            if rec.get("engine") == "codex" and not rec.get("models_actual"):
                found = {}
                for ph in rec["phases"]:
                    found.update(codex_models(ph.get("session_id")))
                rec["models_actual"] = sorted(found)
                rec["model_requested"] = rec.get("model_requested") or (sorted(found)[0] if found else None)
            grade_and_record(case, rec, RUNS / a.run_id / "workspace", False, any(p.get("timed_out") for p in rec["phases"]))
        elif a.cmd == "report":
            report(a.json, a.label)
        elif a.cmd == "export-b6":
            export_b6(a.ledger, a.print_commands)
        elif a.cmd == "b6-report":
            b6_report(a.ledger)
        elif a.cmd == "crosscheck":
            crosscheck(a.run_id)
    except McError as e:
        sys.exit(f"mc: {e}")


if __name__ == "__main__":
    main()
