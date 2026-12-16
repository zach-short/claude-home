"""Record one engineering outcome, then compare similar tasks in the private B6 ledger."""
import argparse
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from itertools import combinations
from pathlib import Path
from statistics import median

import outcomes as b6


def ledger():
    root = Path.home() / ".local/state/agent-outcomes"
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    if root.is_symlink() or root.stat().st_mode & 0o077:
        raise b6.InvalidRecord("Expected a private agent-outcomes directory")
    return root / "outcomes.jsonl"


def build(args):
    c = dict(kind=args.kind, size=args.size, effort=args.effort, verdict=args.verdict)
    for key in ("pair", "quality", "total_tokens", "started_at", "finished_at", "queue_seconds", "review_seconds"):
        if getattr(args, key) is not None:
            c[key] = getattr(args, key)
    if args.first_pass:
        c["first_pass"] = args.first_pass == "yes"
    row = dict(row_id=args.row_id, engine=args.engine, model=args.model, comparison=c)
    if "/" not in args.row_id or not args.row_id.split("/", 1)[1]:
        raise b6.InvalidRecord("Use project/unique-task as the row ID")
    for key in ("fix_rounds", "owner_minutes", "owner_repair_messages", "first_request_at",
                "accepted_at", "wall_seconds"):
        if getattr(args, key) is not None:
            row[key] = getattr(args, key)
    if args.started_at and args.finished_at:
        row.setdefault("wall_seconds", b6.elapsed(c, "started_at", "finished_at"))
    return b6.validate(row)


def accept(path, row_id, when):
    with b6.locked(path):
        rows = b6.read_records(path)
        row = rows.get(row_id)
        if not row or "comparison" not in row:
            raise b6.InvalidRecord("Unknown scorecard row")
        if row.get("accepted_at") not in (None, when):
            raise b6.InvalidRecord("Acceptance was already recorded")
        row["accepted_at"] = when
        b6.validate(row)
        b6.write_records(path, rows)


def cohort(row):
    c = row["comparison"]
    return (row["row_id"].split("/")[0], c["kind"], c["size"], row.get("mode", "standard"))


def worker(row):
    return (row["engine"], row["model"], row["comparison"]["effort"])


def ratio(values):
    known = [v for v in values if v is not None]
    return f"{sum(known)}/{len(known)}" if known else "?"


def mid(values):
    known = [v for v in values if v is not None]
    return f"{median(known):g} (n={len(known)})" if known else "?"


def paired(rows):
    """Require identical frozen case IDs. Never choose the fastest retry."""
    cases = defaultdict(list)
    for row in rows:
        key = row["comparison"].get("pair")
        if key:
            cases[cohort(row), key].append(row)
    for key, group in cases.items():
        if len(group) < 2 or len(set(map(worker, group))) != len(group):
            continue
        for a, b in combinations(sorted(group, key=worker), 2):
            yield key, a, b


def decide(a, b):
    """Compare in strict priority order. A missing measurement is never a tie."""
    left, right = a["comparison"], b["comparison"]
    verdicts = [left["verdict"], right["verdict"]]
    if any(v not in ("pass", "fail") for v in verdicts):
        return "undecided (incomplete)"
    if "pass" not in verdicts:
        return "no winner (both failed)"
    for row in (a, b):
        if row.get("accepted") is False or any(
            (f or {}).get("regressions") for f in (row.get("follow_ups") or {}).values()
        ):
            return "undecided (quality needs review)"
    if "fail" in verdicts:
        return "/".join(worker((a, b)[verdicts.index("pass")])) + " wins on required checks"
    for field, x, y, higher in (
        ("quality", left.get("quality"), right.get("quality"), True),
        ("tokens", left.get("total_tokens"), right.get("total_tokens"), False),
        ("time", a.get("wall_seconds"), b.get("wall_seconds"), False),
    ):
        if x is None or y is None:
            return f"undecided (missing {field})"
        if x != y:
            winner = a if (x > y) == higher else b
            return "/".join(worker(winner)) + " wins on " + field
    return "tie"


def report(rows, now):
    groups = defaultdict(list)
    eligible = [r for r in rows if "comparison" in r]
    for row in eligible:
        groups[cohort(row), worker(row)].append(row)
    yield f"Recorded tasks: {len(eligible)}. Other B6 records omitted: {len(rows)-len(eligible)}."
    yield "Descriptive groups. ? means unknown. Times are medians in seconds unless marked."
    for (group, agent), items in sorted(groups.items()):
        passed = [r for r in items if r["comparison"]["verdict"] == "pass"]
        counts = [r["comparison"]["verdict"] for r in items]
        yield "\n" + " / ".join(group + agent)
        yield "  " + ", ".join(f"{k} {counts.count(k)}" for k in
                              ("pass", "fail", "held", "stopped", "unknown"))
        yield ("  First pass " + ratio(r["comparison"].get("first_pass") for r in items)
               + ", fixes " + mid(r.get("fix_rounds") for r in items)
               + ", owner minutes " + mid(r.get("owner_minutes") for r in items)
               + ", owner corrections " + mid(r.get("owner_repair_messages") for r in items))
        yield ("  Quality " + mid(r["comparison"].get("quality") for r in items)
               + ", tokens " + mid(r["comparison"].get("total_tokens") for r in items))
        yield ("  Time to pass " + mid(r.get("wall_seconds") for r in passed)
               + ", request to acceptance " + mid(b6.elapsed(r, "first_request_at", "accepted_at")
                                                    for r in passed))
        yield ("  Queue " + mid(r["comparison"].get("queue_seconds") for r in items)
               + ", review " + mid(r["comparison"].get("review_seconds") for r in items))
        for days in (7, 30):
            key = f"day_{days}"
            follow = [(r.get("follow_ups") or {}).get(key) or {} for r in passed]
            yield (f"  Day {days} with regressions "
                   + ratio(None if f.get("regressions") is None else f["regressions"] > 0
                           for f in follow))
    matches = list(paired(eligible))
    yield f"\nMatched comparisons: {len(matches)}. Quality first, then tokens, then time."
    yield "Results are provisional. A reported regression suspends the decision."
    for (group, key), a, b in matches:
        def result(r):
            return "/".join(worker(r)) + " " + r["comparison"]["verdict"]
        line = f"  {group[0]} {key[:12]}: {result(a)} vs {result(b)}"
        if all(r["comparison"]["verdict"] == "pass" and r.get("wall_seconds") is not None
               for r in (a, b)):
            line += f" ({a['wall_seconds']:g}s vs {b['wall_seconds']:g}s)"
        yield line + " -> " + decide(a, b)
    yield "\nFollow-ups due after recorded acceptance"
    for r in eligible:
        when = b6.timestamp(r.get("accepted_at"), "accepted_at")
        if when:
            for days in (7, 30):
                f = (r.get("follow_ups") or {}).get(f"day_{days}") or {}
                if now >= when + timedelta(days=days) and f.get("regressions") is None:
                    yield f"  {r['row_id']} day_{days}"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    log = commands.add_parser("record")
    for field in ("row_id", "engine", "model", "kind", "size", "verdict"):
        log.add_argument(field)
    log.add_argument("--effort", default="unknown")
    log.add_argument("--first-pass", choices=("yes", "no"))
    for flag in ("pair", "started-at", "finished-at", "first-request-at", "accepted-at"):
        log.add_argument("--" + flag)
    for flag in ("wall-seconds", "queue-seconds", "review-seconds", "owner-minutes"):
        log.add_argument("--" + flag, type=float)
    for flag in ("quality", "total-tokens", "fix-rounds", "owner-repair-messages"):
        log.add_argument("--" + flag, type=int)
    decision = commands.add_parser("accept")
    decision.add_argument("row_id")
    decision.add_argument("when")
    commands.add_parser("report")
    args = cli.parse_args()
    try:
        path = ledger()
        if args.command == "record":
            b6.append_record(path, build(args))
        elif args.command == "accept":
            accept(path, args.row_id, args.when)
        else:
            rows = list(b6.read_records(path, allow_missing=True).values())
            print("\n".join(report(rows, datetime.now(timezone.utc))))
    except (b6.InvalidRecord, OSError) as exc:
        cli.exit(1, f"scorecard: {exc}\n")


if __name__ == "__main__":
    main()
