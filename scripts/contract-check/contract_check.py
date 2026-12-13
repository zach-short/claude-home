"""Validate a Markdown contract or its pre-build observations. Never run item text."""

import argparse
import datetime
from decimal import Decimal
import hashlib
import json
import re
from pathlib import Path


class Refusal(Exception):
    def __init__(self, reason, witness=None):
        self.reason = reason
        self.witness = witness


def require(condition, reason, witness=None):
    if not condition:
        raise Refusal(reason, witness)


def sections(text):
    """Read a single level-two contract. Ignore examples in fenced code."""
    active = False
    fence = None
    result = {}
    for line in text.splitlines():
        if fence:
            if re.fullmatch(r" {0,3}" + fence + r"\s*", line):
                fence = None
            continue
        start = re.match(r" {0,3}(`{3,}|~{3,})", line)
        if start:
            marker = start[1]
            fence = marker[0] + "{%d,}" % len(marker)
            continue
        if re.match(r"^#{1,2}\s", line):
            active = line.strip() == "## Contract"
            if active:
                require(not result, "duplicate-contract")
                name = "header"
                result[name] = []
        elif active and line.strip():
            if line.startswith("### "):
                name = line[4:].strip().lower()
                require(name and name not in result, "invalid-section")
                result[name] = []
            elif name == "header":
                result[name].append(line.strip())
            elif line.startswith("- "):
                result[name].append(line[2:].strip())
            elif line.startswith("  ") and result[name]:
                result[name][-1] += " " + line.strip()
            else:
                raise Refusal("invalid-list")
    require(result, "missing-contract")
    return result


def fields(lines):
    values = {}
    for line in lines:
        label, sep, value = line.partition(":")
        label = label.strip().lower()
        require(sep and label and label not in values and value.strip(), "invalid-field")
        values[label] = value.strip()
    return values


def entries(parts, title, pattern):
    rows = {}
    for line in parts.get(title, []):
        match = re.fullmatch(pattern, line)
        require(match and match[1] not in rows, "invalid-" + title.replace(" ", "-"))
        rows[match[1]] = match.groups()[1:]
    require(rows, "missing-" + title.replace(" ", "-"))
    return rows


def measurement(lines, mode, checks):
    plan = fields(lines)
    for name in ("metric", "baseline", "budget", "protected checks", "workload",
                 "environment", "timing boundaries", "warm-up"):
        require(name in plan, "missing-" + name.replace(" ", "-"))
    metric = plan["metric"].lower()
    require("units" in plan or re.search(r"\bin [\w%/]+", metric), "missing-units")
    protected = set(re.findall(r"\bC[0-9]+\b", plan["protected checks"]))
    require(protected and protected <= checks.keys(), "invalid-protected-checks")
    warm = plan["warm-up"].lower()
    require("repetitions" in plan or re.search(r"\bmeasure \w+ repetitions?\b", warm),
            "missing-repetitions")
    require("comparison statistic" in plan or re.search(r"\bcompare \w+", warm),
            "missing-comparison-statistic")
    if mode == "Research":
        require("question" in plan and "deliverable" in plan, "missing-research-plan")
        deliverable = plan["deliverable"].lower()
        remaining = deliverable.replace("no product merge", "")
        require(remaining != deliverable and "merge" not in remaining,
                "research-requests-product-merge")
        require(all(word in remaining for word in
                    ("measurement", "reproduc", "competing explanations", "limits")),
                "incomplete-research-deliverable")
        return
    direction = plan.get("direction", metric).lower()
    sense = re.findall(r"\b(lower|higher)\b", direction)
    require(len(sense) == 1, "invalid-direction")
    minimum, _, inline = plan.get("minimum acceptable result", "").partition("Stretch target:")
    require(not (inline and "stretch target" in plan), "duplicate-stretch-target")
    stretch = plan.get("stretch target", inline)
    numbers = []
    for label, value in (("minimum", minimum), ("stretch", stretch),
                         ("baseline", plan["baseline"])):
        values = re.findall(r"(?<![\w.])-?\d+(?:\.\d+)?\b", value)
        require(values, "missing-" + label + "-value")
        numbers.append(Decimal(values[-1]))
    minimum, stretch, baseline = numbers
    require(stretch < minimum < baseline if sense == ["lower"] else
            stretch > minimum > baseline, "invalid-target-order")


def form(text):
    parts = sections(text)
    header = fields(parts["header"])
    mode = header.get("mode", "Standard")
    require(mode in ("Standard", "Optimize", "Research"), "invalid-mode")
    aliases = {"live job state": "job-state", "owner step": "owner-step"}
    surfaces = {aliases.get(s.strip(), s.strip())
                for s in header.get("surface", "").lower().split(",")}
    require(surfaces <= {"screen", "motion", "logic", "job-state", "owner-step", "sensitive"},
            "invalid-surface")
    states = entries(parts, "states to reach", r"(S[0-9]+)\. .+")
    checks = entries(parts, "checks that run", r"(C[0-9]+) \((new|present), (S[0-9]+)\)\. .+")
    for key, (_, state) in checks.items():
        require(state in states, "unknown-state", key)
    if surfaces & {"screen", "motion"}:
        prototype = header.get("prototype state", "")
        if prototype.lower() != "no visible change intended":
            approval = re.fullmatch(
                r".+, (?:approved|with (?:[a-zA-Z]+ )*owner approval dated) (\d{4}-\d\d-\d\d)",
                prototype)
            require(approval, "missing-prototype-or-no-visible-change")
            try:
                datetime.date.fromisoformat(approval[1])
            except ValueError:
                raise Refusal("invalid-approval-date")
        require(any(re.search(r"\bstanding\b.*\blook list\b", line.lower())
                    for line in parts.get("look list", [])), "missing-standing-look-list")
    if "job-state" in surfaces:
        require(any(parts.get("live job script", [])), "missing-live-job-script")
    if "owner-step" in surfaces:
        step = fields(parts.get("owner step", []))
        require({"command", "directory", "machine"} <= step.keys(), "incomplete-owner-step")
        require("dry run" in step, "missing-dry-run")
    if mode != "Standard":
        measurement(parts.get("measurement protocol", []), mode, checks)
    return {"mode": mode, "states": list(states),
            "checks": {key: {"kind": kind, "state": state}
                       for key, (kind, state) in checks.items()}}


def unique_object(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate-result-field")
    return result


def red(contract, observations, base):
    require(isinstance(observations, dict), "invalid-results")
    require(base.strip() and observations.get("base") == base, "wrong-base")
    require(observations.get("item_sha256") == contract["item_sha256"], "wrong-item")
    for group in ("states", "checks"):
        data = observations.get(group)
        require(isinstance(data, dict) and set(data) == set(contract[group]),
                "incomplete-or-extra-" + group)
    for key in contract["states"]:
        require(observations["states"][key] == "reached", "state-unreachable", key)
    for key, check in contract["checks"].items():
        result = observations["checks"][key]
        require(result in ("pass", "assertion-failed"), "check-cannot-run", key)
        if check["kind"] == "new":
            require(result == "assertion-failed", "new-check-passes", key)
        else:
            require(result == "pass", "present-check-fails", key)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("form").add_argument("item", type=Path)
    command = commands.add_parser("red")
    command.add_argument("item", type=Path)
    command.add_argument("results", type=Path)
    command.add_argument("--base", required=True)
    args = parser.parse_args()
    report = {"evidence": [str(args.item)], "verdict": "reject"}
    try:
        raw = args.item.read_bytes()
        report["item_sha256"] = hashlib.sha256(raw).hexdigest()
        report.update(form(raw.decode("utf-8")))
        report["reason"] = "valid-contract"
        if args.action == "red":
            report["base"] = args.base
            report["evidence"].append(str(args.results))
            observations = json.loads(args.results.read_text(encoding="utf-8"),
                                      object_pairs_hook=unique_object)
            red(report, observations, args.base)
            report["reason"] = "baseline-matches-contract"
        report["verdict"] = "accept"
    except Refusal as error:
        report["reason"] = error.reason
        if error.witness:
            report["witness"] = error.witness
    except (OSError, ValueError, RecursionError):
        report["reason"] = "unreadable-input"
    print(json.dumps(report))
    return int(report["verdict"] == "reject")


if __name__ == "__main__":
    raise SystemExit(main())
