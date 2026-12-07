#!/bin/bash
# Keep a 2-3 word topic tag for this Claude Code session in the nvim tabline.
# Fired on UserPromptSubmit; forks to the background immediately so the
# prompt isn't delayed, then asks haiku whether the topic changed.
# No-op when Claude isn't running inside an nvim terminal buffer.

[ -n "$CLAUDE_NVIM_TOPIC" ] && exit 0 # we're the nested `claude -p` call below
[ -z "$NVIM" ] && exit 0

input=$(cat)
prompt=$(printf '%s' "$input" | jq -r '.prompt // ""' | head -c 600)
session=$(printf '%s' "$input" | jq -r '.session_id // "default"')
[ -z "$prompt" ] && exit 0

# Ancestor pids, computed in the parent so the background child can still
# tell nvim which terminal buffer this Claude process lives in
# (matched against b:terminal_job_pid, same as nvim-claude-status.sh).
pids="$$"
pid=$$
for _ in 1 2 3 4 5 6 7 8 9 10; do
    pid=$(ps -o ppid= -p "$pid" 2>/dev/null | tr -d ' ')
    if [ -z "$pid" ] || [ "$pid" -le 1 ]; then
        break
    fi
    pids="$pids,$pid"
done

(
    export CLAUDE_NVIM_TOPIC=1
    statedir="$HOME/.cache/claude-topic"
    mkdir -p "$statedir"
    tagfile="$statedir/$session"
    current=$(cat "$tagfile" 2>/dev/null)

    reply=$(claude -p --model haiku "You maintain a 2-3 word tag naming what a coding session is about, shown in an editor tab.
Current tag: \"${current:-none}\"
Latest user message:
---
$prompt
---
If the current tag still fits, or the message is too vague to tell (\"continue\", \"yes\", \"fix that\"), reply with exactly KEEP.
Otherwise reply with a new tag: at most 3 short words, plain text.
Reply with only KEEP or the tag, nothing else." 2>/dev/null)

    # Sanitize: strip to safe chars, cap at 3 words
    tag=$(printf '%s' "$reply" | tr '\n' ' ' | sed 's/[^A-Za-z0-9 ._-]//g' |
        awk '{n=(NF<3?NF:3); for(i=1;i<=n;i++) printf "%s%s", $i, (i<n?" ":"")}')

    [ -z "$tag" ] || [ "$tag" = "KEEP" ] && exit 0
    [ "$tag" = "$current" ] && exit 0

    printf '%s' "$tag" >"$tagfile"
    nvim --server "$NVIM" --remote-expr \
        "v:lua.ClaudeTopicUpdate('$tag', [$pids])" >/dev/null 2>&1
) </dev/null >/dev/null 2>&1 &

exit 0
