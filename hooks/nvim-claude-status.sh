#!/bin/bash

[ -n "$CLAUDE_NVIM_TOPIC" ] && exit 0
[ -z "$NVIM" ] && exit 0
status="$1"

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
