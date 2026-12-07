#!/bin/bash
# PreToolUse on Edit|Write|NotebookEdit. Denies any edit outside one folder while a freeze is on.
#
# Why: model-routing.md records that "a subagent spawned into the shared worktree will edit
# source even when asked only to review". The fix was a separate worktree and a diffstat check.
# This hook makes a read-only agent unable to edit.
#
# A freeze is on when either of these names a folder:
#   1. the environment variable CLAUDE_FREEZE_DIR
#   2. a file named .claude-freeze in the session's working directory or any parent, whose
#      first line is the folder (the marker file carries the signal into a subagent that
#      does not inherit the environment)
# With no freeze, every edit is allowed and the hook does nothing. With a freeze on, any
# parse or path error DENIES the edit (fail closed).
IFS= read -r -d '' PROGRAM <<'PY'
import json, os, sys


def deny(reason):
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }))
    sys.exit(0)


def freeze_dir(cwd):
    env = os.environ.get("CLAUDE_FREEZE_DIR")
    if env:
        return env
    d = os.path.abspath(cwd or os.getcwd())
    while True:
        marker = os.path.join(d, ".claude-freeze")
        if os.path.isfile(marker):
            try:
                return open(marker).readline().strip() or None
            except Exception:
                return "<unreadable marker>"
        parent = os.path.dirname(d)
        if parent == d:
            return None
        d = parent


try:
    raw = sys.stdin.read()
    payload = json.loads(raw) if raw.strip() else {}
except Exception:
    payload = None

cwd = os.getcwd() if payload is None else payload.get("cwd")
frozen = freeze_dir(cwd)
if not frozen:
    sys.exit(0)

if payload is None:
    deny("freeze-guard: a freeze is on and the hook input could not be read, so the edit is refused.")

inp = payload.get("tool_input", {}) or {}
target = inp.get("file_path") or inp.get("notebook_path")
if not target:
    deny("freeze-guard: a freeze is on and the edit names no file path, so it is refused.")

try:
    root = os.path.realpath(os.path.expanduser(frozen))
    full = os.path.realpath(os.path.join(cwd or "", os.path.expanduser(target)))
except Exception:
    deny("freeze-guard: a freeze is on and the path could not be resolved, so the edit is refused.")

if full != root and not full.startswith(root + os.sep):
    deny(f"freeze-guard: edits are frozen to {root}. {full} is outside it. Write the report there, or ask the owner to lift the freeze.")
sys.exit(0)
PY
INPUT=$(cat)
printf '%s' "$INPUT" | python3 -c "$PROGRAM"
exit $?
