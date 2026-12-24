"""Summarize local Claude subagent activity without printing transcript content."""

import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


def instant(value):
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.utcoffset() is None:
        raise ValueError("Include a time zone")
    return result.astimezone(timezone.utc)


TOKEN_FIELDS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")


def token_counts(messages):
    totals = {}
    for field in TOKEN_FIELDS:
        values = [usage.get(field) for usage in messages.values()]
        totals[field] = sum(values) if values and all(type(n) is int and n >= 0 for n in values) else None
    return totals


def activity(path, start, end):
    usage = {}
    missing_id = False
    settings = set()
    minutes = set()
    skipped = 0
    with path.open(encoding="utf-8") as records:
        for line in records:
            try:
                record = json.loads(line)
                if record.get("type") != "assistant":
                    continue
                moment = instant(record["timestamp"])
                if not start <= moment < end:
                    continue
                model = record["message"].get("model")
                if model == "<synthetic>":
                    continue
                message = record["message"]
                message_id = message.get("id")
                if isinstance(message_id, str) and message_id:
                    if isinstance(message.get("usage"), dict):
                        usage[message_id] = message["usage"]
                    else:
                        usage.setdefault(message_id, {})
                else:
                    missing_id = True
                effort = record.get("perTurnEffort") or record.get("effort")
                settings.add((model or "unknown", effort or "unknown"))
                minutes.add(moment.replace(second=0, microsecond=0))
            except (AttributeError, KeyError, TypeError, ValueError):
                skipped += 1
    return settings, minutes, skipped, token_counts({} if missing_id else usage)


def summarize(sessions, start, end):
    paths = {path.resolve() for session in sessions
             for path in (session.with_suffix("") / "subagents").glob("agent-*.jsonl")}
    active = Counter()
    totals = Counter()
    agents = []
    skipped = 0
    for path in sorted(paths):
        settings, minutes, errors, tokens = activity(path, start, end)
        skipped += errors
        if not minutes:
            continue
        active.update(minutes)
        label = ", ".join(f"{model} / {effort}" for model, effort in sorted(settings))
        totals[label] += 1
        agents.append(dict(agent=path.stem, observed=label, tokens=tokens, first_minute=min(minutes).isoformat(),
                           last_minute=max(minutes).isoformat(), active_minutes=len(minutes)))
    peak = max(active.values(), default=0)
    return dict(agents=agents, counts=totals, peak_agents_per_minute=peak,
                peak_minutes=sorted(t.isoformat() for t, count in active.items() if count == peak),
                unreadable_rows=skipped)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("start", type=instant, help="ISO timestamp with offset, inclusive")
    parser.add_argument("end", type=instant, help="ISO timestamp with offset, exclusive")
    parser.add_argument("sessions", nargs="+", type=Path, help="Claude parent session .jsonl files")
    args = parser.parse_args()
    if args.start >= args.end or any(not p.is_file() for p in args.sessions):
        parser.error("Supply an increasing time range and existing session files")
    result = summarize(args.sessions, args.start, args.end)
    if not result["agents"]:
        parser.error("No matching subagent activity. Report coverage as unknown.")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
