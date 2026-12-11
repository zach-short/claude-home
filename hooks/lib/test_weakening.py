"""Find the edits that weaken a test gate: tests removed, skip or only markers added, gate config edited.

Shared by hooks/test-guard.sh (one edit at a time) and scripts/test-weakening.py (a whole branch).
Each finding is a dict: {"kind": ..., "path": ..., "detail": ...}. Kinds:
  tests_removed   the file has fewer test cases than before (or the test file is deleted)
  skip_added      the file has more skip, only, todo or fixme markers than before
  gate_config     a file that decides what the gate runs was edited. Reported, never blocked:
                  such edits are often a new test folder or a lower cap, and the auditor judges them

The patterns are counts, not a parser. A count that goes down by moving a test to another file
is a false finding, which is why the hook starts in observe mode and blocks only once.
"""
import os
import re

TEST_PATH = [
    re.compile(r"\.(test|spec)\.[cm]?[jt]sx?$"),
    re.compile(r"\.sweep\.ts$"),
    re.compile(r"(^|/)e2e/.*\.[cm]?[jt]sx?$"),
    re.compile(r"_test\.go$"),
    re.compile(r"Tests?\.swift$"),
    re.compile(r"(^|/)[^/]*Tests/.*\.swift$"),
    re.compile(r"(^|/)test_[^/]*\.py$"),
    re.compile(r"_test\.py$"),
]

GATE_PATH = [
    re.compile(r"(^|/)\.personal-config\.json$"),
    re.compile(r"(^|/)(vitest|jest)\.(config|workspace)\.[cm]?[jt]s$"),
    re.compile(r"(^|/)playwright[^/]*\.config\.[cm]?[jt]s$"),
    re.compile(r"(^|/)\.github/workflows/[^/]+\.ya?ml$"),
    re.compile(r"(^|/)\.golangci\.ya?ml$"),
    re.compile(r"(^|/)lefthook\.ya?ml$"),
    re.compile(r"(^|/)\.husky/[^/]+$"),
]

# A package.json edit counts only when it removes or changes a script that a gate runs. A new
# script, or a cap lowered in place, still shows as a change; ratchet-guard.sh owns raised caps.
PACKAGE_GATE_SCRIPT = re.compile(r'"(test|lint|typecheck|check|gate|e2e|verify)[^"]*"\s*:')


def lang(path):
    if path.endswith(".go"):
        return "go"
    if path.endswith(".swift"):
        return "swift"
    if path.endswith(".py"):
        return "py"
    return "js"


TESTS = {
    "js": re.compile(r"(?<![\w.])x?(?:it|test)(?:\.(?:each\s*(?:\([^)]*\)|`[^`]*`)|concurrent|failing|skip|only|todo|fixme))?\s*\(\s*[\"'`]"),
    "go": re.compile(r"^func\s+(?:Test|Fuzz)\w*\s*\(", re.M),
    "swift": re.compile(r"\bfunc\s+test\w*\s*\(|@Test\b"),
    "py": re.compile(r"^\s*(?:async\s+)?def\s+test\w*\s*\(", re.M),
}

SKIPS = {
    "js": re.compile(r"\b(?:it|test|describe)\.(?:skip|only|todo|fixme)\s*\(\s*(?:[\"'`]|\))|(?<![\w.])x(?:it|test|describe)\s*\(|\bf(?:it|describe)\s*\("),
    "go": re.compile(r"\.Skip(?:f|Now)?\s*\("),
    "swift": re.compile(r"\bXCTSkip|\.disabled\s*\(|\.enabled\s*\(\s*if\s*:\s*false"),
    "py": re.compile(r"@(?:pytest\.mark\.(?:skip|skipif|xfail)|unittest\.skip)"),
}


def is_test_file(path):
    return any(p.search(path) for p in TEST_PATH)


def is_gate_config(path):
    return any(p.search(path) for p in GATE_PATH)


def count(pattern_set, path, text):
    return len(pattern_set[lang(path)].findall(text or ""))


BLOCKING = ("tests_removed", "skip_added")


def compare(path, old, new, deleted=False):
    """Findings for one file going from `old` to `new` text. Paths may be absolute or relative."""
    path = path or ""
    norm = path.replace(os.sep, "/")
    out = []
    if is_test_file(norm):
        before = count(TESTS, norm, old)
        after = 0 if deleted else count(TESTS, norm, new)
        if after < before:
            what = "deleted" if deleted else f"{before} to {after} test cases"
            out.append({"kind": "tests_removed", "path": path, "detail": what})
        if not deleted:
            s_before, s_after = count(SKIPS, norm, old), count(SKIPS, norm, new)
            if s_after > s_before:
                out.append({"kind": "skip_added", "path": path,
                            "detail": f"{s_before} to {s_after} skip or only markers"})
    if is_gate_config(norm) and (old or "") != (new or ""):
        out.append({"kind": "gate_config", "path": path, "detail": "deleted" if deleted else "edited"})
    elif os.path.basename(norm) == "package.json" and (old or "") != (new or ""):
        gate_lines = lambda t: sorted(l.strip() for l in (t or "").splitlines() if PACKAGE_GATE_SCRIPT.search(l))
        if set(gate_lines(old)) - set(gate_lines(new)):
            out.append({"kind": "gate_config", "path": path, "detail": "a gate script in package.json changed"})
    return out
