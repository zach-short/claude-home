"""The observe switch for new hooks, and the log every hook in observe or block mode writes.

A new blocking hook starts in observe mode: it logs what it would have blocked and allows the
call. After a week, `scripts/hook-observe.py` shows the log, and the owner sets the mode to
"block" in hooks/modes.json, or fixes the false findings first.

Mode, first match wins:
  1. CLAUDE_HOOK_MODE_<NAME> in the environment (NAME upper case, dashes as underscores)
  2. hooks/modes.json next to the real hook file
  3. "observe", so a hook missing from modes.json never blocks
Values: observe, block, off.
"""
import datetime
import json
import os

HERE = os.path.dirname(os.path.realpath(__file__))
MODES = os.path.join(os.path.dirname(HERE), "modes.json")
STATE = os.path.join(os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state"), "claude-hooks")


def mode(name):
    env = os.environ.get("CLAUDE_HOOK_MODE_" + name.upper().replace("-", "_"))
    if env in ("observe", "block", "off"):
        return env
    try:
        with open(MODES) as f:
            value = (json.load(f).get(name) or {}).get("mode")
    except Exception:
        value = None
    return value if value in ("observe", "block", "off") else "observe"


def log(name, record):
    """Append one JSON line to <state>/claude-hooks/<name>.jsonl. Never raises."""
    try:
        os.makedirs(STATE, exist_ok=True)
        record = dict(record)
        record.setdefault("ts", datetime.datetime.now().astimezone().isoformat(timespec="seconds"))
        with open(os.path.join(STATE, name + ".jsonl"), "a") as f:
            f.write(json.dumps(record) + "\n")
    except Exception:
        pass


def seen_before(name, key):
    """True if `key` was recorded for this hook before; records it either way. Used by block-once."""
    path = os.path.join(STATE, name + ".seen")
    try:
        with open(path) as f:
            if key in (line.strip() for line in f):
                return True
    except FileNotFoundError:
        pass
    except Exception:
        return False
    try:
        os.makedirs(STATE, exist_ok=True)
        with open(path, "a") as f:
            f.write(key + "\n")
    except Exception:
        pass
    return False
