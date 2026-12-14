"""B4 offline trial. Read one synthetic JSON record from stdin.

An allow verdict describes the supplied evidence only. This script cannot
authenticate the row, diff, observations or approval, and never authorizes
a merge. Only the logic and screen fixture formats are supported.
"""

import json
import re
import sys
from datetime import datetime
from decimal import Decimal
from fractions import Fraction
from statistics import median
from unicodedata import normalize


class Refusal(Exception):
    pass


def require(condition, reason, detail):
    if not condition:
        raise Refusal(reason, detail)


def text(value, field):
    require(isinstance(value, str) and value and value == value.strip()
            and value.isprintable(), "invalid-text", field)
    return value


def mapping(value, field):
    require(isinstance(value, dict) and value, "missing-or-empty-object", field)
    for key in value:
        text(key, field + " key")
    return value


def fields(value, field, required, optional=""):
    mapping(value, field)
    for key in required.split():
        require(key in value, "missing-field", f"{field}.{key}")
    require(value.keys() <= set(required.split() + optional.split()),
            "unexpected-field", field)
    return value


def names(value, field):
    require(isinstance(value, list) and value, "missing-or-empty-list", field)
    result = {text(item, field) for item in value}
    require(len(value) == len(result), "duplicate-entry", field)
    return result


def timestamp(value, field):
    pattern = (r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}"
               r"(?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])")
    require(re.fullmatch(pattern, text(value, field)) and not value.endswith("-00:00"),
            "invalid-timestamp", field)
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise Refusal("invalid-timestamp", field) from None


def path_parts(path, field="changed_paths"):
    prefix = field == "view_path_prefixes"
    path = text(path, field)
    require(path.endswith("/") == prefix and "\\" not in path and ":" not in path,
            "invalid-path", field)
    parts = path.removesuffix("/").split("/")
    require(all(part and part == part.strip() and part not in (".", "..")
                for part in parts), "invalid-path", field)
    return tuple(normalize("NFC", part.casefold()) for part in parts)


def check_paths(project, candidate, screen):
    prefixes = names(project["view_path_prefixes"], "view_path_prefixes")
    folders = {path_parts(prefix, "view_path_prefixes") for prefix in prefixes}
    changed = names(candidate["changed_paths"], "changed_paths")
    files = {path_parts(path) for path in changed}
    touches_view = any(path[:len(folder)] == folder for path in files for folder in folders)
    require(screen or not touches_view, "path-conflicts-with-logic-class", "changed_paths")
    require(not screen or touches_view, "no-screen-path", "changed_paths")


def check_screen(row, evidence, revision, first_build):
    approval = fields(evidence["prototype_approval"], "prototype_approval",
                      "state approved_at")
    require(approval["state"] == text(row["prototype_state"], "prototype_state"),
            "prototype-state-mismatch", "prototype_approval.state")
    approved = timestamp(approval["approved_at"], "approved_at")
    require(approved < first_build, "prototype-approved-after-first-build",
            "approved_at must precede first_build_at")

    require("checker" in evidence, "missing-checker-evidence", "evidence.checker")
    checker = fields(evidence["checker"], "checker", "revision checks answers")
    require(checker["revision"] == revision, "checker-checked-older-revision",
            "checker.revision differs from candidate.revision")
    checks = mapping(checker["checks"], "checks")
    required = names(row["required_checks"], "required_checks")
    require(required <= checks.keys(), "missing-screen-check", "checker.checks")
    for key, result in checks.items():
        require(result == "pass", "mandatory-screen-check-failed", f"checks.{key}")

    answers = mapping(checker["answers"], "answers")
    states = names(row["required_states"], "required_states")
    looks = names(row["required_look_items"], "required_look_items")
    require(states <= answers.keys(), "missing-screen-state", "checker.answers")
    for state, items in answers.items():
        location = f"answers.{state}"
        require(looks <= mapping(items, location).keys(), "missing-look-item", location)
        for item, result in items.items():
            field = f"{location}.{item}"
            fields(result, field, "observation crop answer")
            text(result["observation"], field + ".observation")
            path_parts(result["crop"], field + ".crop")
            require(result["answer"] != "cannot tell", "checker-cannot-tell", field)
            require(result["answer"] == "pass", "look-item-failed", field)


def number(value, field):
    require(type(value) in (int, float, Decimal), "invalid-number", field)
    decimal = Decimal(str(value)) if type(value) is float else Decimal(value)
    require(decimal.is_finite() and abs(decimal.as_tuple().exponent) <= 1000,
            "invalid-number", field)
    return Fraction(decimal)


def samples(run, field):
    fields(run, field, "revision samples")
    text(run["revision"], field + ".revision")
    values = run["samples"]
    require(isinstance(values, list) and len(values) >= 2,
            "missing-repetitions", field + ".samples")
    return [number(value, field + ".samples") for value in values]


def check_optimization(row, verification, revision):
    metric = fields(row["measurement"], "measurement",
                    "metric units direction minimum_acceptable stretch_target statistic protocol")
    for key in ("metric", "units", "protocol"):
        text(metric[key], "measurement." + key)
    require(metric["statistic"] == "median", "unsupported-statistic", "measurement.statistic")
    require(metric["direction"] in ("lower", "higher"), "invalid-direction", "measurement.direction")
    fields(verification, "verification",
           "independent protocol states_exercised protected_checks baseline candidate")
    require(verification["independent"] is True, "not-independent", "verification.independent")
    require(verification["protocol"] == metric["protocol"], "protocol-changed", "verification.protocol")
    states = names(row["required_states"], "required_states")
    exercised = names(verification["states_exercised"], "states_exercised")
    require(states <= exercised, "required-state-skipped", "verification.states_exercised")
    expected = mapping(row["protected_checks"], "row.protected_checks")
    observed = mapping(verification["protected_checks"], "verification.protected_checks")
    require(expected.keys() == observed.keys(), "protected-check-set-changed", "protected_checks")
    for key, version in expected.items():
        field = f"protected_checks.{key}"
        check = fields(observed[key], field, "version result")
        require(check["version"] == text(version, field), "protected-check-weakened", field)
        require(check["result"] == "pass", "protected-check-failed", field)

    before = samples(verification["baseline"], "baseline")
    after = samples(verification["candidate"], "candidate")
    require(verification["candidate"]["revision"] == revision,
            "stale-measurement", "verification.candidate.revision")
    require(verification["baseline"]["revision"] != revision,
            "same-revision", "verification.baseline.revision")
    require(len(before) == len(after), "unequal-repetitions", "verification")
    # Orient both comparisons so that smaller is better.
    sign = 1 if metric["direction"] == "lower" else -1
    limit = number(metric["minimum_acceptable"], "minimum_acceptable")
    target = number(metric["stretch_target"], "stretch_target")
    if metric["units"] in ("ns", "us", "µs", "ms", "s", "seconds", "min", "h"):
        require(min(limit, target, min(before), min(after)) >= 0,
                "negative-duration", "timing thresholds and samples must be nonnegative")
    require(sign * target < sign * limit < sign * median(before),
            "invalid-target-order", "measurement")
    require(sign * median(after) <= sign * limit, "mandatory-threshold-missed", "candidate median")
    # The trial lacks a noise estimate. Hold overlapping ranges for review.
    require(max(sign * x for x in after) < min(sign * x for x in before),
            "inconclusive-improvement", "sample ranges overlap")


def inspect_record(record):
    fields(record, "record", "project row candidate evidence")
    row = mapping(record["row"], "row")
    mode = row.get("mode", "Standard")
    require(mode != "Research", "research-cannot-merge-product", "row.mode")
    require(mode in ("Standard", "Optimize"), "unsupported-mode", "row.mode")
    require(row.get("surface") in ("logic", "screen"), "unsupported-surface", "row.surface")
    screen = row["surface"] == "screen"
    row_keys = "surface"
    evidence_keys = "gates"
    if screen or mode == "Optimize":
        row_keys += " required_states"
    if screen:
        row_keys += " required_checks required_look_items prototype_state"
        evidence_keys += " prototype_approval"
    if mode == "Optimize":
        row_keys += " protected_checks measurement"
        evidence_keys += " verification"
    fields(row, "row", row_keys, "mode")
    evidence = fields(record["evidence"], "evidence", evidence_keys,
                      "audit checker" if screen else "audit")
    project = fields(record["project"], "project", "view_path_prefixes logic_audit_required")
    candidate = fields(record["candidate"], "candidate", "revision first_build_at changed_paths")
    revision = text(candidate["revision"], "candidate.revision")
    first_build = timestamp(candidate["first_build_at"], "first_build_at")
    check_paths(project, candidate, screen)
    gates = mapping(evidence["gates"], "gates")
    require("unit" in gates, "missing-unit-gate", "gates.unit")
    for key, result in gates.items():
        require(result == "pass", "mandatory-gate-failed", f"gates.{key}")
    audit = project["logic_audit_required"]
    require(type(audit) is bool, "invalid-audit-policy", "project.logic_audit_required")
    if not screen and audit:
        require("audit" in evidence, "required-audit-missing", "evidence.audit")
    if "audit" in evidence:
        require(evidence["audit"] == "pass", "audit-failed", "evidence.audit")
    if screen:
        check_screen(row, evidence, revision, first_build)
    if mode == "Optimize":
        check_optimization(row, evidence["verification"], revision)
        return "mandatory-threshold-and-checks-pass"
    return "screen-evidence-passes" if screen else "gates-and-required-audit-pass"


def refusal(reason, detail):
    return dict(offline_only=True, verdict="refuse", reason=reason, detail=detail)


def validate(record):
    """Return the offline verdict for a decoded JSON record. Never read files."""
    try:
        reason = inspect_record(record)
    except Refusal as error:
        return refusal(*error.args)
    return dict(offline_only=True, verdict="allow", reason=reason,
                detail="Synthetic evidence only. No merge authorization.")


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate-field", "JSON object")
        result[key] = value
    return result


def main():
    try:
        record = json.loads(sys.stdin.buffer.read().decode("utf-8"),
                            object_pairs_hook=unique_fields, parse_float=Decimal)
        result = validate(record)
    except Refusal as error:
        result = refusal(*error.args)
    except (ValueError, RecursionError, ArithmeticError):
        result = refusal("invalid-json", "Expected a single UTF-8 JSON record.")
    print(json.dumps(result))
    return int(result["verdict"] != "allow")


if __name__ == "__main__":
    sys.exit(main())
