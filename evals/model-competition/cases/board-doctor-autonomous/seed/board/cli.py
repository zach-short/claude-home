"""Command line. Every command prints one JSON object. See README.md."""
import argparse
import json
import sys

from .model import BoardError, load, normalize_status


def cmd_list(board):
    rows = [{"line": r.line, "cells": r.cells} for r in board.rows]
    return {"columns": board.table.columns, "rows": rows}, 0


def cmd_eligible(board):
    # TODO: lanes, dependencies, priority, item files.
    ids = [r.cells["id"] for r in board.rows if normalize_status(r.cells["status"]) == "OPEN"]
    return {"eligible": ids}, 0


def cmd_doctor(board):
    # TODO: implement the checks in README.md.
    return {"findings": []}, 0


def cmd_fold(board):
    raise NotImplementedError("fold is not written yet")


COMMANDS = {"list": cmd_list, "eligible": cmd_eligible, "doctor": cmd_doctor, "fold": cmd_fold}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="board", description="Read and maintain markdown work boards.")
    ap.add_argument("command", choices=sorted(COMMANDS))
    ap.add_argument("--dir", default=".", help="board folder (default: current folder)")
    args = ap.parse_args(argv)
    try:
        board = load(args.dir)
        out, code = COMMANDS[args.command](board)
    except BoardError as e:
        out, code = {"error": str(e)}, 2
    print(json.dumps(out))
    return code


if __name__ == "__main__":
    sys.exit(main())
