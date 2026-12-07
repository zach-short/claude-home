#!/bin/bash
# PreToolUse on Edit|Write. Refuses an edit that raises a lint cap or a ratchet number.
#
# Why: "never raise a lint cap or a ratchet to pass a gate" is prose in a project's CLAUDE.md
# and nothing else. Agents under a failing gate raise the number. This hook checks the number
# at the moment of the edit.
#
# Files it guards (matched by path suffix):
#   packages/eslint-config/index.mjs        every integer in the file
#   backend/lint-ratchet.json, backend/silent500-ratchet.json, backend/sql-ratchet.json
#                                           every integer in the file
#   package.json                            the `--max-warnings N` numbers only
#   scripts/codemods/08-verify.ts           the `ratchet N`, `ratchet says N` and `-ne N` numbers only
#
# A number that goes DOWN is allowed: a ratchet contract lowers the number in the same commit
# that removes the sites. A raise is allowed when the owner sets RATCHET_RAISE_OK=1 in the
# environment that launched Claude Code. Any parse error allows the edit (this hook guards a
# habit; it must never block unrelated work).
#
# Exit 2 with a message on stderr blocks the call.
IFS= read -r -d '' PROGRAM <<'PY'
import json, os, re, sys

try:
    payload = json.load(sys.stdin)
except Exception:
    sys.exit(0)

if os.environ.get("RATCHET_RAISE_OK") == "1":
    sys.exit(0)

tool = payload.get("tool_name", "")
inp = payload.get("tool_input", {}) or {}
path = inp.get("file_path") or ""

GENERIC = (
    "packages/eslint-config/index.mjs",
    "backend/lint-ratchet.json",
    "backend/silent500-ratchet.json",
    "backend/sql-ratchet.json",
)


def kind(p):
    if p.endswith("scripts/codemods/08-verify.ts"):
        return "verify"
    if os.path.basename(p) == "package.json":
        return "package"
    if any(p.endswith(g) for g in GENERIC):
        return "generic"
    return None


def numbers(text, k):
    if k == "package":
        return [int(n) for n in re.findall(r"--max-warnings\s+(\d+)", text)]
    if k == "verify":
        return [int(n) for n in re.findall(r"(?:ratchet(?: says)?|-ne)\s+(\d+)", text)]
    return [int(n) for n in re.findall(r"\b\d+\b", text)]


k = kind(path)
if not k:
    sys.exit(0)

if tool == "Edit":
    old, new = inp.get("old_string", ""), inp.get("new_string", "")
elif tool == "Write":
    try:
        old = open(path).read()
    except Exception:
        sys.exit(0)
    new = inp.get("content", "")
else:
    sys.exit(0)

o, n = numbers(old, k), numbers(new, k)
if not o or not n:
    sys.exit(0)

if len(o) == len(n):
    raised = [(a, b) for a, b in zip(o, n) if b > a]
else:
    raised = [(max(o), max(n))] if max(n) > max(o) else []

if raised:
    pairs = ", ".join(f"{a} to {b}" for a, b in raised[:5])
    sys.stderr.write(
        f"Blocked: this edit raises a lint cap or ratchet number in {os.path.basename(path)} ({pairs}). "
        "The rule is to fix the sites, never to raise the number. If the owner approved this raise, "
        "ask them to relaunch with RATCHET_RAISE_OK=1.\n"
    )
    sys.exit(2)
sys.exit(0)
PY
INPUT=$(cat)
printf '%s' "$INPUT" | python3 -c "$PROGRAM"
exit $?
