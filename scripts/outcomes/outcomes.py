"""Write and summarize one outcome record per row."""

import argparse
from contextlib import contextmanager
from datetime import datetime
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile


ROLES = ("plan", "build", "check", "review", "decide", "report", "fix")
DAYS = ("day_7", "day_30")
FOLLOW_UP_COUNTS = ("regressions", "maintenance_items")
COUNTS = (
    "fix_rounds", "checker_findings", "owner_findings",
    "owner_taste_findings", "owner_repair_messages",
)
MEASURES = ("wall_seconds", "owner_minutes")
TIMESTAMPS = ("first_request_at", "approved_at", "phone_at", "accepted_at")
CLOCKS = {
    "approval_to_phone_seconds": ("approved_at", "phone_at"),
    "request_to_acceptance_seconds": ("first_request_at", "accepted_at"),
}
OPTIMIZATION_NUMBERS = (
    "baseline", "target", "elapsed_seconds", "verified_result", "remaining_gap",
)
IDENTIFIER = r"[A-Za-z0-9][A-Za-z0-9_.:/+-]{0,127}"
LABEL = r"[A-Za-z0-9][A-Za-z0-9_.+ /()-]{0,79}"
TIMESTAMP = re.compile(
    r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
    r"(?:\.[0-9]{1,6})?(?:Z|[+-][0-9]{2}:[0-9]{2})"
)


class InvalidRecord(ValueError):
    pass


def object_fields(value, field, allowed, required=()):
    if not isinstance(value, dict):
        raise InvalidRecord(f"{field} must be an object")
    if value.keys() - set(allowed):
        raise InvalidRecord(f"{field} contains an unexpected field")
    missing = set(required) - value.keys()
    if missing:
        raise InvalidRecord(f"{field} is missing {', '.join(sorted(missing))}")
    return value


def number(value, field, *, count=False, signed=False):
    if value is None:
        return
    valid = type(value) is int if count else (
        type(value) in (int, float) and abs(value) <= sys.float_info.max and math.isfinite(value)
    )
    if not valid or (not signed and value < 0):
        description = "a nonnegative integer" if count else (
            "a finite number" if signed else "a nonnegative finite number"
        )
        raise InvalidRecord(f"{field} must be {description} or null")


def label(value, field, pattern=LABEL):
    if not isinstance(value, str) or not re.fullmatch(pattern, value):
        raise InvalidRecord(f"{field} must be a short label")


def boolean(value, field):
    if value is not None and type(value) is not bool:
        raise InvalidRecord(f"{field} must be a boolean or null")


def choice(value, field, options):
    if value not in options:
        raise InvalidRecord(f"{field} has an unsupported value")


def timestamp(value, field):
    if value is None:
        return None
    if isinstance(value, str) and TIMESTAMP.fullmatch(value):
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            pass
    raise InvalidRecord(f"{field} must be an ISO timestamp with an offset or null")


def token_counts(value, field):
    if value is not None:
        for role, count in object_fields(value, field, ROLES).items():
            number(count, f"{field}.{role}", count=True)


def usage_reading(value, field):
    if value is None:
        return
    object_fields(value, field, ("read_at", "windows"), ("read_at", "windows"))
    if timestamp(value["read_at"], f"{field}.read_at") is None:
        raise InvalidRecord(f"{field}.read_at is required for a reading")
    if not isinstance(value["windows"], dict):
        raise InvalidRecord(f"{field}.windows must be an object")
    for name, percentage in value["windows"].items():
        label(name, f"{field} window name", IDENTIFIER)
        number(percentage, f"{field} window percentage")


def follow_up(value, field):
    if value is None:
        return
    object_fields(value, field, FOLLOW_UP_COUNTS)
    for name in FOLLOW_UP_COUNTS:
        number(value.get(name), f"{field}.{name}", count=True)


def validate_optimization(value):
    fields = (
        "metric", "unit", "direction", "baseline_revision", "candidate_revision",
        "evidence_path", "attempts", "tokens_by_role", "target_attained", "bound_proven",
        "stop_reason", *OPTIMIZATION_NUMBERS,
    )
    object_fields(value, "optimization", (*fields, "proof_sha256"), fields)
    for field in ("metric", "unit"):
        label(value[field], f"optimization.{field}")
    choice(value["direction"], "optimization.direction", ("lower", "higher"))
    for field in ("baseline_revision", "candidate_revision"):
        if value[field] is not None:
            label(value[field], f"optimization.{field}", r"[0-9a-f]{7,64}")
    evidence_path = value["evidence_path"]
    if evidence_path is not None:
        label(evidence_path, "optimization.evidence_path", IDENTIFIER)
        if ":" in evidence_path or ".." in Path(evidence_path).parts:
            raise InvalidRecord("optimization.evidence_path must be relative to run storage")
    for name in OPTIMIZATION_NUMBERS:
        number(value[name], f"optimization.{name}", signed=name in (
            "baseline", "target", "verified_result",
        ))
    number(value["attempts"], "optimization.attempts", count=True)
    token_counts(value["tokens_by_role"], "optimization.tokens_by_role")
    boolean(value["target_attained"], "optimization.target_attained")
    boolean(value["bound_proven"], "optimization.bound_proven")
    choice(value["stop_reason"], "optimization.stop_reason", (
        None, "target_met", "budget", "bound", "no_improvement", "completed", "blocked", "failed",
    ))
    if value["stop_reason"] == "target_met" and value["target_attained"] is False:
        raise InvalidRecord("optimization.target_met conflicts with target_attained")
    if value["stop_reason"] == "bound" and value["bound_proven"] is not True:
        raise InvalidRecord("optimization.bound conflicts with bound_proven")
    if value["bound_proven"] is True:
        label(value.get("proof_sha256"), "optimization.proof_sha256", r"[0-9a-f]{64}")
        if any(value[k] is None for k in ("baseline", "target", "verified_result",
                                          "evidence_path", "baseline_revision",
                                          "candidate_revision")):
            raise InvalidRecord("bound requires revisions, measurements and evidence")
    elif "proof_sha256" in value:
        raise InvalidRecord("proof digest without a bound")
    gap = value["remaining_gap"]
    if value["target"] is not None and value["verified_result"] is not None:
        target, result = value["target"], value["verified_result"]
        gap = max(0, result - target if value["direction"] == "lower" else target - result)
        if value["target_attained"] is not None and value["target_attained"] != (gap == 0):
            raise InvalidRecord("optimization.target_attained disagrees with the verified result")
        if value["remaining_gap"] is not None and not math.isclose(value["remaining_gap"], gap):
            raise InvalidRecord("optimization.remaining_gap disagrees with the verified result")
    if value["stop_reason"] == "target_met" and gap is not None and gap > 0:
        raise InvalidRecord("optimization.target_met conflicts with a positive gap")


def validate_comparison(record):
    fields = ("kind", "size", "effort", "verdict")
    c = record["comparison"]
    object_fields(c, "comparison", (*fields, "pair", "first_pass", "quality", "total_tokens", "started_at",
                                  "finished_at", "queue_seconds", "review_seconds"), fields)
    choice(c["kind"], "kind", ("feature", "fix", "refactor", "tests", "review", "other"))
    choice(c["size"], "size", ("small", "medium", "large", "unknown"))
    choice(c["effort"], "effort", ("low", "medium", "high", "xhigh", "max", "unknown"))
    choice(c["verdict"], "verdict", ("pass", "fail", "held", "stopped", "unknown"))
    if "pair" in c:
        label(c["pair"], "pair", r"[0-9a-f]{64}")
    for key in ("quality", "total_tokens"):
        number(c.get(key), key, count=True)
    if c.get("quality") is not None and c["quality"] > 100:
        raise InvalidRecord("quality must be in 0..100")
    if c.get("total_tokens") == 0:
        raise InvalidRecord("Use an unknown for missing token usage")
    if c.get("total_tokens") and sum(n or 0 for n in (record.get("tokens_by_role") or {}).values()) > c["total_tokens"]:
        raise InvalidRecord("role counts exceed total tokens")
    boolean(c.get("first_pass"), "first_pass")
    if c.get("first_pass") and (record.get("fix_rounds") or c["verdict"] != "pass"):
        raise InvalidRecord("first_pass needs a pass with no fix rounds")
    if c["verdict"] != "pass" and (record.get("accepted") or record.get("accepted_at")):
        raise InvalidRecord("acceptance requires a passing verdict")
    start = timestamp(c.get("started_at"), "started_at")
    end = timestamp(c.get("finished_at"), "finished_at")
    if start and end:
        seconds = (end - start).total_seconds()
        if seconds < 0 or record.get("wall_seconds") != seconds:
            raise InvalidRecord("wall_seconds must match the start and finish")
    accepted = timestamp(record.get("accepted_at"), "accepted_at")
    if accepted and end and accepted < end:
        raise InvalidRecord("Acceptance cannot precede the verdict")
    for field in ("queue_seconds", "review_seconds"):
        n = c.get(field)
        number(n, field)
        if n is not None and record.get("wall_seconds") is not None and n > record["wall_seconds"]:
            raise InvalidRecord(f"{field} exceeds wall_seconds")


def validate(record):
    required = ("row_id", "engine", "model")
    object_fields(record, "record", (
        *required, *TIMESTAMPS, *COUNTS, *MEASURES, "mode", "accepted",
        "tokens_by_role", "usage_before", "usage_after", "follow_ups", "optimization", "comparison",
    ), required)
    label(record["row_id"], "row_id", IDENTIFIER)
    for field in ("engine", "model"):
        label(record[field], field)
    for field in COUNTS:
        number(record.get(field), field, count=True)
    for field in MEASURES:
        number(record.get(field), field)
    times = {field: timestamp(record.get(field), field) for field in TIMESTAMPS}
    known_times = [(field, value) for field, value in times.items() if value is not None]
    for (start, start_time), (end, end_time) in zip(known_times, known_times[1:]):
        if end_time < start_time:
            raise InvalidRecord(f"{end} precedes {start}")
    boolean(record.get("accepted"), "accepted")
    if record.get("accepted") is False and times["accepted_at"] is not None:
        raise InvalidRecord("accepted_at requires an accepted or unspecified outcome")
    token_counts(record.get("tokens_by_role"), "tokens_by_role")
    for field in ("usage_before", "usage_after"):
        usage_reading(record.get(field), field)
    if record.get("usage_before") is not None and record.get("usage_after") is not None:
        if timestamp(record["usage_after"]["read_at"], "usage_after.read_at") < timestamp(
            record["usage_before"]["read_at"], "usage_before.read_at"
        ):
            raise InvalidRecord("usage_after precedes usage_before")
    follow_ups = record.get("follow_ups")
    if follow_ups is None:
        follow_ups = {}
    object_fields(follow_ups, "follow_ups", DAYS)
    for day, values in follow_ups.items():
        follow_up(values, f"follow_ups.{day}")
    mode = record.get("mode", "standard")
    choice(mode, "mode", ("standard", "optimize", "research"))
    if mode != "standard":
        validate_optimization(record.get("optimization"))
    elif record.get("optimization") is not None:
        raise InvalidRecord("optimization requires optimize or research mode")
    if "comparison" in record:
        validate_comparison(record)
    return record


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InvalidRecord("JSON contains a duplicate field")
        result[key] = value
    return result


def reject_constant(_):
    raise InvalidRecord("JSON contains a nonfinite number")


def parse_json(line):
    try:
        return json.loads(line, object_pairs_hook=unique_fields, parse_constant=reject_constant)
    except (json.JSONDecodeError, UnicodeDecodeError, RecursionError, ValueError) as error:
        if isinstance(error, InvalidRecord):
            raise
        raise InvalidRecord("invalid JSON") from error


def read_records(path, *, allow_missing=False):
    try:
        stream = path.open("rb")
    except FileNotFoundError:
        if allow_missing:
            return {}
        raise
    records = {}
    with stream:
        for line_number, line in enumerate(stream, 1):
            try:
                if not line.endswith(b"\n"):
                    raise InvalidRecord("record lacks a newline")
                record = validate(parse_json(line))
                row_id = record["row_id"]
                if row_id in records:
                    raise InvalidRecord("duplicate row_id")
                records[row_id] = record
            except InvalidRecord as error:
                raise InvalidRecord(f"ledger line {line_number}: {error}") from error
    return records


@contextmanager
def locked(path):
    # This file stays in place while the ledger inode changes.
    lock_path = path.with_name(path.name + ".lock")
    with os.fdopen(os.open(lock_path, os.O_WRONLY | os.O_CREAT, 0o600), "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def write_records(path, records):
    # Commit the full snapshot so a failed write cannot leave half a line.
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="\n", dir=path.parent, delete=False
    ) as stream:
        temporary = Path(stream.name)
        try:
            for record in records.values():
                print(json.dumps(record, allow_nan=False, separators=(",", ":")), file=stream)
            stream.flush()
            os.fsync(stream.fileno())
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def matching_retry(existing, submitted):
    # A replay can predate follow-ups. It must agree on every count it supplies.
    current, retry = existing.copy(), submitted.copy()
    if "comparison" in current and "accepted_at" not in retry:
        current.pop("accepted_at", None)
    known = current.pop("follow_ups", None) or {}
    supplied = retry.pop("follow_ups", None) or {}
    return current == retry and all(
        (known.get(day) or {}).get(field) == value
        for day, counts in supplied.items()
        for field, value in (counts or {}).items() if value is not None
    )


def verify_bound(path, record):
    """Check a reviewed proof packet. The reviewer must verify the premises."""
    opt = record.get("optimization")
    if not opt or opt["bound_proven"] is not True:
        return
    try:
        packet = (path.parent / opt["evidence_path"]).resolve(strict=True)
    except (OSError, RuntimeError) as error:
        raise InvalidRecord("missing private bound evidence") from error
    if path.parent not in packet.parents or not packet.is_file():
        raise InvalidRecord("missing private bound evidence")
    raw = packet.read_bytes()
    if hashlib.sha256(raw).hexdigest() != opt["proof_sha256"]:
        raise InvalidRecord("bound evidence changed")
    proof = parse_json(raw)
    keys = ("row_id", "measurement", "claim", "bound", "scope", "constraint", "derivation",
            "challenge", "reproduction", "author", "reviewer", "review", "verdict")
    object_fields(proof, "bound evidence", keys, keys)
    for field in keys:
        if field not in ("measurement", "bound"):
            if not isinstance(proof[field], str) or not proof[field].strip():
                raise InvalidRecord(f"missing bound evidence: {field}")
    if (proof["author"].strip().casefold() == proof["reviewer"].strip().casefold()
            or proof["verdict"] != "confirmed"):
        raise InvalidRecord("bound lacks independent confirmation")
    expected = {key: opt[key] for key in ("metric", "unit", "direction", "baseline_revision",
                                        "candidate_revision", "baseline", "target", "verified_result")}
    measurement = object_fields(proof["measurement"], "measurement", expected, expected)
    for name in ("baseline", "target", "verified_result"):
        number(measurement[name], name, signed=True)
    if proof["row_id"] != record["row_id"] or measurement != expected:
        raise InvalidRecord("bound evidence does not match the row")
    bound = proof["bound"]
    number(bound, "bound", signed=True)
    if bound is None:
        raise InvalidRecord("missing numeric bound")
    sign = 1 if opt["direction"] == "lower" else -1
    if any(sign * bound > sign * opt[k] for k in ("baseline", "verified_result")):
        raise InvalidRecord("a measured result contradicts the bound")
    choice(proof["claim"], "claim", ("target_excluded", "optimum"))
    if proof["claim"] == "optimum":
        if bound != opt["verified_result"]:
            raise InvalidRecord("best result does not attain the claimed optimum")
    elif sign * bound <= sign * opt["target"]:
        raise InvalidRecord("bound does not exclude the target")


def append_record(path, record):
    row_id = record["row_id"]
    verify_bound(path, record)
    with locked(path):
        records = read_records(path, allow_missing=True)
        if row_id in records:
            if not matching_retry(records[row_id], record):
                raise InvalidRecord("row_id already has a different record")
            return
        records[row_id] = record
        write_records(path, records)


def update_follow_up(path, row_id, day, values):
    follow_up(values, day)
    if not values:
        raise InvalidRecord("provide at least one follow-up count")
    with locked(path):
        records = read_records(path)
        if row_id not in records:
            raise InvalidRecord("row_id is absent from the ledger")
        record = records[row_id]
        follow_ups = record["follow_ups"] = record.get("follow_ups") or {}
        counts = follow_ups.get(day) or {}
        for field, value in values.items():
            if counts.get(field) is not None and counts[field] != value:
                raise InvalidRecord(f"{day}.{field} already has a different count")
        if all(counts.get(field) == value for field, value in values.items()):
            return
        follow_ups[day] = {**counts, **values}
        write_records(path, records)


def measure(values):
    known = [value for value in values if value is not None]
    total = sum(known) if known else None
    if isinstance(total, float) and not math.isfinite(total):
        raise InvalidRecord("numeric total exceeds the supported range")
    return {"sum": total, "known_rows": len(known), "unknown_rows": len(values) - len(known)}


def flags(values):
    return {
        "yes": values.count(True), "no": values.count(False), "unknown": values.count(None),
    }


def elapsed(record, start, end):
    start_time = timestamp(record.get(start), start)
    end_time = timestamp(record.get(end), end)
    if start_time is not None and end_time is not None:
        return (end_time - start_time).total_seconds()
    return None


def reading_coverage(records, field):
    known = sum(record.get(field) is not None for record in records)
    return {"known_rows": known, "unknown_rows": len(records) - known}


def summarize(records):
    measurements = {
        name: measure([record.get(name) for record in records]) for name in (*MEASURES, *COUNTS)
    }
    measurements.update({
        clock: measure([elapsed(record, *endpoints) for record in records])
        for clock, endpoints in CLOCKS.items()
    })
    optimization = [record["optimization"] for record in records
                    if record.get("mode", "standard") != "standard"]
    stop_reasons = [item["stop_reason"] for item in optimization]
    return {
        "rows": len(records),
        "modes": {mode: sum(record.get("mode", "standard") == mode for record in records)
                  for mode in ("standard", "optimize", "research")},
        "measurements": measurements,
        "tokens_by_role": {
            role: measure([(record.get("tokens_by_role") or {}).get(role) for record in records])
            for role in ROLES
        },
        "usage_readings": {
            field: reading_coverage(records, field) for field in ("usage_before", "usage_after")
        },
        "accepted": flags([
            True if record.get("accepted_at") is not None else record.get("accepted")
            for record in records
        ]),
        "follow_ups": {
            day: {
                field: measure([
                    ((record.get("follow_ups") or {}).get(day) or {}).get(field)
                    for record in records
                ])
                for field in FOLLOW_UP_COUNTS
            }
            for day in DAYS
        },
        "optimization": {
            "attempts": measure([item["attempts"] for item in optimization]),
            "elapsed_seconds": measure([item["elapsed_seconds"] for item in optimization]),
            "tokens_by_role": {
                role: measure([(item["tokens_by_role"] or {}).get(role) for item in optimization])
                for role in ROLES
            },
            "target_attained": flags([item["target_attained"] for item in optimization]),
            "bound_proven": flags([item["bound_proven"] for item in optimization]),
            "stop_reasons": {
                reason: stop_reasons.count(reason)
                for reason in sorted({reason for reason in stop_reasons if reason is not None})
            } | {"unknown": stop_reasons.count(None)},
        },
    }


def report(records):
    groups = {}
    for record in records:
        group = (record["engine"], record["model"])
        groups.setdefault(group, []).append(record)
    return {
        **summarize(records),
        "by_engine_model": [
            {"engine": engine, "model": model, **summarize(members)}
            for (engine, model), members in sorted(groups.items())
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    append = commands.add_parser("append", help="read one row object from standard input")
    append.add_argument("ledger", type=Path)
    followup = commands.add_parser("follow-up", help="fill unknown counts for one row and day")
    followup.add_argument("ledger", type=Path)
    followup.add_argument("row_id")
    followup.add_argument("day", choices=DAYS)
    totals = commands.add_parser("totals", help="validate the ledger and print JSON totals")
    totals.add_argument("ledger", type=Path)
    for field in FOLLOW_UP_COUNTS:
        followup.add_argument("--" + field.replace("_", "-"), type=int)
    args = parser.parse_args()

    try:
        if args.command == "append":
            append_record(args.ledger.resolve(), validate(parse_json(sys.stdin.buffer.read())))
        elif args.command == "follow-up":
            label(args.row_id, "row_id", IDENTIFIER)
            values = {field: getattr(args, field) for field in FOLLOW_UP_COUNTS
                      if getattr(args, field) is not None}
            update_follow_up(args.ledger.resolve(), args.row_id, args.day, values)
        else:
            records = read_records(args.ledger)
            print(json.dumps(report(list(records.values())), indent=2, allow_nan=False))
    except InvalidRecord as error:
        parser.exit(1, f"outcomes: {error}\n")
    except OSError as error:
        parser.exit(1, f"outcomes: {error.strerror}\n")


if __name__ == "__main__":
    main()
