#!/usr/bin/python3
"""Status line command for Claude Code: write the usage reading file and print one short line.

Claude Code sends one JSON object on standard input when a session starts and after each reply.
For a plan sign-in the object holds `rate_limits`, with one object for each limit window. This
script copies each window that has a `used_percentage` into a reading file and prints the same
numbers, which Claude Code shows as the status line. It makes no network call and no model call.
It always exits 0, so a fault here never stops a session.

Usage: usage-reading.py <subscription name>

The reading file is <dir>/<subscription name>.json, where <dir> is $USAGE_READING_DIR or
~/.claude/usage. Its form:

    {"subscription": "main", "read_at": 1765500000, "source": "official",
     "windows": [{"name": "seven_day", "used_percentage": 41.0, "resets_at": 1765900000}]}

`read_at` and `resets_at` are Unix seconds. A reader must treat an old `read_at` as no reading.
"""
import json
import os
import re
import sys
import tempfile
import time

SHORT = {"five_hour": "5h", "seven_day": "7d"}


def windows(data):
    limits = data.get("rate_limits")
    if not isinstance(limits, dict):
        return []
    found = []
    for name in sorted(limits):
        window = limits[name]
        if not isinstance(window, dict):
            continue
        used = window.get("used_percentage")
        if isinstance(used, bool) or not isinstance(used, (int, float)):
            continue
        resets = window.get("resets_at")
        if isinstance(resets, bool) or not isinstance(resets, (int, float)):
            resets = None
        found.append({"name": name, "used_percentage": float(used),
                      "resets_at": None if resets is None else int(resets)})
    return found


def write(folder, name, found):
    os.makedirs(folder, exist_ok=True)
    reading = {"subscription": name, "read_at": int(time.time()), "source": "official",
               "windows": found}
    handle, temp = tempfile.mkstemp(dir=folder, prefix="." + name + ".")
    with os.fdopen(handle, "w") as out:
        json.dump(reading, out)
        out.write("\n")
    os.replace(temp, os.path.join(folder, name + ".json"))


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else ""
    if not re.fullmatch(r"[a-z0-9-]{1,32}", name):
        return
    found = windows(json.load(sys.stdin))
    if not found:
        return
    folder = os.environ.get("USAGE_READING_DIR") or os.path.expanduser("~/.claude/usage")
    write(folder, name, found)
    print(" · ".join("%s %d%%" % (SHORT.get(w["name"], w["name"]), round(w["used_percentage"]))
                     for w in found))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
