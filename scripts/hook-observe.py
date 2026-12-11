#!/usr/bin/env python3
"""Show what a hook in observe mode would have blocked, to decide whether it may block.

    hook-observe.py              every hook that has a log
    hook-observe.py test-guard   one hook, with each finding

Reads ~/.local/state/claude-hooks/<hook>.jsonl (hooks/lib/hook_mode.py writes it) and the mode in
hooks/modes.json. For each would-block line, decide: a real weakening (good, the hook may block)
or a false finding (fix the pattern first). Set "mode": "block" in hooks/modes.json when the
false findings are few enough that a block once is cheaper than the misses.
"""
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "hooks", "lib"))
import hook_mode  # noqa: E402


def main(argv):
    names = argv[1:]
    if not names and os.path.isdir(hook_mode.STATE):
        names = sorted(f[:-6] for f in os.listdir(hook_mode.STATE) if f.endswith(".jsonl"))
    if not names:
        print(f"No hook logs in {hook_mode.STATE}.")
        return 0
    for name in names:
        path = os.path.join(hook_mode.STATE, name + ".jsonl")
        rows = []
        if os.path.exists(path):
            with open(path) as f:
                rows = [json.loads(l) for l in f if l.strip()]
        actions = collections.Counter(r.get("action") for r in rows)
        kinds = collections.Counter(f["kind"] for r in rows for f in r.get("findings", []))
        first = rows[0]["ts"][:10] if rows else "-"
        print(f"{name}: mode {hook_mode.mode(name)}, {len(rows)} lines since {first}")
        print("  actions: " + (", ".join(f"{k} {v}" for k, v in actions.items()) or "none"))
        print("  kinds:   " + (", ".join(f"{k} {v}" for k, v in kinds.items()) or "none"))
        if len(argv) > 1:
            for r in rows[-40:]:
                what = "; ".join(f"{f['kind']} {f['detail']}" for f in r.get("findings", []))
                print(f"  {r.get('ts', '')[:16]}  {r.get('action')}  {r.get('path')}  {what}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
