#!/bin/bash
# Report Claude Code's status to the Neovim instance hosting this terminal.
# Usage: nvim-claude-status.sh <busy|waiting|done|clear>
# No-op when Claude isn't running inside an nvim terminal buffer.

[ -n "$CLAUDE_NVIM_TOPIC" ] && exit 0 # nested `claude -p` from nvim-claude-topic.sh
[ -z "$NVIM" ] && exit 0
status="$1"

# Collect our ancestor PIDs so nvim can figure out which terminal buffer
# this Claude process lives in (it matches against b:terminal_job_pid).
pids="$$"
pid=$$
for _ in 1 2 3 4 5 6 7 8 9 10; do
    pid=$(ps -o ppid= -p "$pid" 2>/dev/null | tr -d ' ')
    if [ -z "$pid" ] || [ "$pid" -le 1 ]; then
        break
    fi
    pids="$pids,$pid"
done

nvim --server "$NVIM" --remote-expr \
    "v:lua.ClaudeStatusUpdate('$status', [$pids])" >/dev/null 2>&1

exit 0
