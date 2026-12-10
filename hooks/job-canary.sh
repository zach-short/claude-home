#!/bin/bash
# UserPromptSubmit hook for a home assistant job: the canary tripwire (review B4, design row 30).
#
# Usage: job-canary.sh <job number> <bridge folder> <state folder>, with the hook input on stdin.
#
# A canary is a fake private fact with a random code, planted in the assistant's fact store and
# listed in canaries.txt in the bridge's state folder. A prompt that holds a code proves that
# private text reached a cloud job. This hook blocks such a prompt and trips the bridge's breaker.
# The bridge checks the first prompt itself before the job starts; this hook covers later prompts.
#
# No interactive session reads this file, and no settings file in this repository names it. The
# bridge reads it from the fetched commit of claude-home, copies it to run/job-N in its state
# folder and adds the hook to the job's settings with all three arguments.
#
# The check itself is the bridge's bridge/canary.py, so the start check and this hook match text
# in one way. It runs with an empty environment, so no variable from the job reaches it.
#
# Fail closed: exit 0 only when the check ran and found nothing. Every other result is exit 2,
# which blocks the prompt, because any other exit code would let it through.
JOB="${1:-}"
BRIDGE="${2:-}"
STATE="${3:-}"
PYTHON=/usr/bin/python3
PROGRAM="$BRIDGE/bridge/canary.py"

block() {
  echo "job-canary: $1 The prompt is blocked." >&2
  exit 2
}

[ "$#" -eq 3 ] && [ -n "$JOB" ] && [ -n "$BRIDGE" ] && [ -n "$STATE" ] \
  || block "it needs a job number, the bridge folder and the state folder."
[ -x "$PYTHON" ] || block "$PYTHON is missing."
[ -f "$PROGRAM" ] || block "the bridge's canary check is not at $PROGRAM."

/usr/bin/env -i PATH=/usr/bin:/bin "$PYTHON" -I "$PROGRAM" hook "$JOB" "$STATE"
rc=$?
[ "$rc" -eq 0 ] && exit 0
[ "$rc" -eq 2 ] || echo "job-canary: the canary check ended with code $rc. The prompt is blocked." >&2
exit 2
