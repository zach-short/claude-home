#!/bin/bash
# PreToolUse on Edit|Write. Flags an edit that weakens a test gate: test cases removed, a skip
# or only marker added. It also logs, never blocks, an edit to a gate's own config
# (.personal-config.json, the test runner configs, CI workflows, the gate scripts in package.json).
#
# Why: ratchet-guard.sh exists because agents under a failing gate raised the number. Deleting
# or skipping the failing test is the same move by another route. The detection lives in
# hooks/lib/test_weakening.py, which scripts/test-weakening.py also uses on a whole branch, so
# the delegate auditor sees the routes this hook cannot (sed, git rm, a Bash heredoc).
#
# Mode comes from hooks/modes.json (see hooks/lib/hook_mode.py):
#   observe  log what it would block, allow the edit (every new hook starts here)
#   block    block once with a reason; the same edit made again is allowed and logged, because
#            a real refactor moves and deletes tests and must not be stuck
#   off      do nothing
# The log is ~/.local/state/claude-hooks/test-guard.jsonl. Any error allows the edit.
IFS= read -r -d '' PROGRAM <<'PY'
import hashlib, json, os, sys
sys.path.insert(0, os.path.join(os.environ["HOOK_DIR"], "lib"))
try:
    import hook_mode, test_weakening
    payload = json.load(sys.stdin)
except Exception:
    sys.exit(0)

NAME = "test-guard"
mode = hook_mode.mode(NAME)
if mode == "off":
    sys.exit(0)

tool = payload.get("tool_name", "")
inp = payload.get("tool_input", {}) or {}
path = inp.get("file_path") or ""
if not path:
    sys.exit(0)
norm = path.replace(os.sep, "/")
if not (test_weakening.is_test_file(norm) or test_weakening.is_gate_config(norm)
        or os.path.basename(norm) == "package.json"):
    sys.exit(0)

try:
    with open(path) as f:
        old = f.read()
except FileNotFoundError:
    old = ""
except Exception:
    sys.exit(0)

if tool == "Write":
    new = inp.get("content", "")
elif tool == "Edit":
    a, b = inp.get("old_string", ""), inp.get("new_string", "")
    if not a or a not in old:
        sys.exit(0)
    new = old.replace(a, b) if inp.get("replace_all") else old.replace(a, b, 1)
else:
    sys.exit(0)

findings = test_weakening.compare(path, old, new)
if not findings:
    sys.exit(0)

key = hashlib.sha256(json.dumps([path, tool, inp.get("old_string"), inp.get("new_string"),
                                 inp.get("content")]).encode()).hexdigest()[:16]
record = {"mode": mode, "cwd": payload.get("cwd"), "session": payload.get("session_id"),
          "tool": tool, "path": path, "findings": findings, "key": key}

blocking = [f for f in findings if f["kind"] in test_weakening.BLOCKING]
if not blocking:
    hook_mode.log(NAME, dict(record, action="flagged"))
    sys.exit(0)

if mode == "observe":
    hook_mode.log(NAME, dict(record, action="would-block"))
    sys.exit(0)

if hook_mode.seen_before(NAME, key):
    hook_mode.log(NAME, dict(record, action="allowed-after-block"))
    sys.exit(0)

hook_mode.log(NAME, dict(record, action="blocked"))
lines = "; ".join(f"{f['kind']}: {f['detail']}" for f in blocking)
sys.stderr.write(
    f"test-guard: this edit weakens a gate in {os.path.basename(path)} ({lines}). "
    "Do not delete, skip or loosen a test to make a gate pass: fix the code. If this is a real "
    "refactor (the test moves, is replaced, or the owner asked for it), make the same edit again "
    "and name the reason in your report. The edit is logged for the auditor.\n"
)
sys.exit(2)
PY
HOOK_DIR="$(cd "$(dirname "$(readlink -f "$0" 2>/dev/null || python3 -c 'import os,sys;print(os.path.realpath(sys.argv[1]))' "$0")")" && pwd)"
export HOOK_DIR
INPUT=$(cat)
printf '%s' "$INPUT" | python3 -c "$PROGRAM"
exit $?
