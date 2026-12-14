"""Reserve a finite number of optional optimization attempts across workers."""

import argparse
import json
import os
from pathlib import Path
import sqlite3
import sys
import time


def change(db, args, now):
    if args.action == "init":
        db.execute("CREATE TABLE budget (start, cutoff, deadline, attempts, last_seen, review)")
        db.execute("INSERT INTO budget VALUES (?, ?, ?, ?, ?, NULL)",
                   (now, now + args.seconds - args.reserve, now + args.seconds,
                    args.attempts, now))
        db.execute("CREATE TABLE trials (id INTEGER PRIMARY KEY, started, result, ended)")
    row = db.execute("SELECT cutoff, deadline, attempts, last_seen, review FROM budget").fetchone()
    if row is None:
        raise ValueError("missing search budget")
    cutoff, deadline, cap, last, review = row
    if now < last:
        raise ValueError("clock moved backwards, reconcile before continuing")
    db.execute("UPDATE budget SET last_seen = ?", (now,))
    results = [row[0] for row in db.execute("SELECT result FROM trials ORDER BY id")]
    pending = bool(results and results[-1] is None)
    if args.action == "finish":
        if not pending or args.id != len(results):
            raise ValueError("no matching pending attempt")
        db.execute("UPDATE trials SET result = ?, ended = ? WHERE id = ?",
                   (args.result, now, args.id))
        results[-1] = args.result
        pending = False
    if now >= deadline:
        status = "deadline"
    elif review is not None:
        status = "closed"
    elif args.action == "review" and not pending:
        db.execute("UPDATE budget SET review = ?", (now,))
        status = "review_reserved"
    elif now >= cutoff:
        status = "verify"
    elif pending:
        status = "pending"
    elif results and results[-1] in ("met", "stop"):
        status = results[-1]
    elif len(results) >= cap:
        status = "cap"
    elif results[-2:] == ["flat", "flat"]:
        status = "plateau"
    else:
        status = "ready"
    if args.action == "reserve" and status == "ready":
        db.execute("INSERT INTO trials (started) VALUES (?)", (now,))
        results.append(None)
        status = "reserved"
    return {"status": status, "charged": len(results), "cap": cap, "results": results,
            "search_until": cutoff, "deadline": deadline}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    sub = parser.add_subparsers(dest="action", required=True)
    init = sub.add_parser("init")
    init.add_argument("--seconds", type=int, required=True)
    init.add_argument("--reserve", type=int, required=True)
    init.add_argument("--attempts", type=int, default=6)
    sub.add_parser("status")
    sub.add_parser("reserve")
    sub.add_parser("review")
    finish = sub.add_parser("finish")
    finish.add_argument("id", type=int)
    finish.add_argument("result", choices=("met", "gain", "flat", "stop"))
    args = parser.parse_args()
    if args.action == "init":
        if not (0 < args.reserve < args.seconds and args.attempts > 0):
            parser.error("need a positive cap and a verification reserve inside the budget")
        os.close(os.open(args.ledger, os.O_EXCL | os.O_CREAT | os.O_WRONLY, 0o600))
    db = sqlite3.connect(args.ledger.resolve().as_uri() + "?mode=rw", uri=True, timeout=3)
    try:
        with db:
            db.execute("BEGIN IMMEDIATE")
            result = change(db, args, time.time())
    finally:
        db.close()
    print(json.dumps(result))
    permit = {"reserve": "reserved", "review": "review_reserved"}
    return int(args.action in permit and result["status"] != permit[args.action])


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, sqlite3.Error, OverflowError) as error:
        sys.exit(f"search budget: {error}")
