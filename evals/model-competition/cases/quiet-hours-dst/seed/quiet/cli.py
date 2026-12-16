"""Command line: status and next change, printed as JSON."""
import argparse
import json
import sys
from datetime import datetime

from .rules import load_rules
from .schedule import active_rules, next_change


def parse_instant(text):
    value = datetime.fromisoformat(text.replace("Z", "+00:00"))
    if value.tzinfo is None:
        raise ValueError("--at needs a time zone, for example 2026-11-02T03:30:00Z")
    return value


def main(argv=None):
    ap = argparse.ArgumentParser(prog="quiet")
    ap.add_argument("command", choices=["status", "next"])
    ap.add_argument("--rules", required=True)
    ap.add_argument("--tz", required=True)
    ap.add_argument("--at", required=True)
    args = ap.parse_args(argv)
    try:
        rules = load_rules(args.rules)
        at = parse_instant(args.at)
        if args.command == "status":
            names = active_rules(rules, at, args.tz)
            out = {"blocked": bool(names), "rules": names}
        else:
            change = next_change(rules, at, args.tz)
            out = {"next_change": change.strftime("%Y-%m-%dT%H:%M:%SZ") if change else None}
    except (OSError, ValueError) as e:
        print(json.dumps({"error": str(e)}))
        return 2
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
