"""Command line: python3 -m rollup report LOGDIR [--json] [--out FILE]."""
import argparse
import sys
from pathlib import Path

from .ledger import read_logs
from .summary import build, render_json, render_text


def main(argv=None):
    ap = argparse.ArgumentParser(prog="rollup", description="Total token usage in agent event logs.")
    sub = ap.add_subparsers(dest="command", required=True)
    rep = sub.add_parser("report", help="print usage per day, model and session")
    rep.add_argument("logdir", help="folder that holds .jsonl event logs, searched recursively")
    rep.add_argument("--json", action="store_true", help="print JSON instead of tables")
    rep.add_argument("--out", help="write the report to this file instead of standard output")
    args = ap.parse_args(argv)

    if not Path(args.logdir).is_dir():
        print(f"rollup: no such folder: {args.logdir}", file=sys.stderr)
        return 2
    report = build(read_logs(args.logdir))
    text = render_json(report) if args.json else render_text(report)
    data = text.encode("utf-8")
    if args.out:
        Path(args.out).write_bytes(data)
    else:
        sys.stdout.buffer.write(data)
        sys.stdout.flush()
    return 0
