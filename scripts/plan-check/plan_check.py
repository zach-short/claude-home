"""Read a run manifest and Markdown boards. Print a plan without dispatching work."""

import argparse
import json
import re
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

REPO = r"[a-zA-Z0-9_.-]+"
TASK = rf"{REPO}:[0-9]+"
CROSS = rf"(?:.*/)?({REPO})/(?:PASSOFF\.md|passoff/README\.md) item ([0-9]+)"
HEADER = ["#", "Task", "Status", "Model", "Lane", "Waits on", "Files it owns"]


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    result = {}
    for name, value in pairs:
        require(name not in result, f"Duplicate field {name}")
        result[name] = value
    return result


def read_board(repo, path):
    found = False
    active = False
    for line, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        text = raw.strip()
        where = f"{path}:{line}"
        if not text.startswith("|"):
            active = False
            continue
        cells = [s.strip() for s in text[1:-1].split("|")]
        if cells == HEADER:
            active = True
            continue
        if active and all(re.fullmatch(r":?-{3,}:?", s) for s in cells):
            continue
        if not active and not re.match(r"\|\s*\d", text):
            continue
        require(active and text.endswith("|") and len(cells) == len(HEADER)
                and all(cells[:4]) and re.fullmatch("[0-9]+", cells[0]), f"Invalid row at {where}")
        number, _, status, model, _, waits, _ = cells
        if status.startswith("`") and status.endswith("`"):
            status = status[1:-1]
        if re.fullmatch(r"COMMITTED, \d{4}-\d\d-\d\d, [0-9a-f]{7,64}(?: \([^)]+\))?", status):
            status = "COMMITTED"
        elif re.fullmatch(r"DONE, [0-9]{4}-[0-9]{2}-[0-9]{2}", status):
            status = "DONE"
        elif re.fullmatch(r"HELD, [0-9]{4}-[0-9]{2}-[0-9]{2}[:,] .+", status):
            pass
        elif re.fullmatch(r"SUPERSEDED, [0-9]{4}-[0-9]{2}-[0-9]{2}, by [0-9]+", status):
            pass
        elif re.fullmatch(r"`OPEN` \(.+\)", status):
            status = "OPEN WITH NOTE"
        else:
            require(status in {"OPEN", "HELD", "WAITING ON OWNER", "IN PROGRESS", "IN FLIGHT"},
                    f"Unknown status at {where}")
        found = True
        yield f"{repo}:{number}", (where, status, model, waits or "-")
    require(found, f"No board rows in {path}")


def plan(path):
    config = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)
    fields = {"boards", "target", "aliases", "conditions", "holds"}
    require(isinstance(config, dict) and config.keys() <= fields, "Invalid manifest fields")
    for name in fields - {"target"}:
        require(isinstance(config.setdefault(name, {}), dict), f"Invalid {name}")
    aliases = config["aliases"]
    rows = {}
    for repo, file in config["boards"].items():
        require(re.fullmatch(REPO, repo) and isinstance(file, str), "Invalid board")
        for name, row in read_board(repo, path.parent / file):
            require(name not in rows, f"Duplicate row {name}")
            rows[name] = row
    require(aliases.keys() <= rows.keys(), "Unknown alias source")
    for dest in aliases.values():
        require(isinstance(dest, str) and re.fullmatch(TASK, dest)
                and dest not in rows, f"Invalid alias destination {dest}")
    require(len(set(aliases.values())) == len(aliases), "Duplicate alias destination")
    source_repo = {aliases.get(k, k): k.split(":")[0] for k in rows}
    rows = {aliases.get(k, k): v for k, v in rows.items()}
    target = config.get("target")
    require(isinstance(target, str) and target in rows, "Unknown objective target")
    done = {k for k, (_, s, _, _) in rows.items() if s == "COMMITTED"}
    held = {k for k, (_, s, _, _) in rows.items() if s.startswith("HELD") or s == "WAITING ON OWNER"}
    holds = config["holds"]
    require(holds.keys() <= rows.keys() - done and
            all(isinstance(v, str) and v.strip() for v in holds.values()), "Invalid holds")
    reasons = {k: [s] for k, (_, s, _, _) in rows.items()
               if s not in {"OPEN", "COMMITTED", "IN FLIGHT", "IN PROGRESS"}}
    for k, reason in holds.items():
        reasons.setdefault(k, []).append(reason)

    approvals = {}
    missing = {}
    explicit = {}
    for label, spec in config["conditions"].items():
        require(label.strip() and label != "-" and isinstance(spec, dict)
                and spec.keys() <= {"kind", "met", "rows", "phase"}
                and spec.get("kind") in ("owner", "external", "setup", "sensitive")
                and type(spec.get("met")) is bool, f"Invalid condition {label}")
        phase = spec.get("phase", "start")
        affected = spec.get("rows", [])
        require(phase in ("start", "live", "recovery") and isinstance(affected, list)
                and all(isinstance(k, str) and k in rows for k in affected)
                and (phase == "start" or affected), f"Invalid scope for {label}")
        explicit[label] = set(affected)

    deps = {}
    for k, (where, _, _, waits) in rows.items():
        deps[k] = set()
        for ref in ([] if waits == "-" else waits.split(",")):
            ref = ref.strip()
            partial = re.fullmatch(r"([0-9]+) \((?:[\w.-]+ part|shared files)\)", ref)
            if partial:
                ref = partial[1]
            cross = re.fullmatch(CROSS, ref)
            if cross:
                ref = ":".join(cross.groups())
            elif re.fullmatch("[0-9]+", ref):
                ref = f"{source_repo[k]}:{ref}"
            elif not re.fullmatch(TASK, ref):
                require(ref in explicit and config["conditions"][ref].get("phase", "start") == "start",
                        f"Unresolved wait {ref} at {where}")
                explicit[ref].add(k)
                continue
            ref = aliases.get(ref, ref)
            require(ref in rows, f"Unresolved dependency {ref} at {where}")
            require(ref not in deps[k], f"Repeated dependency {ref} at {where}")
            deps[k].add(ref)

    for label, affected in explicit.items():
        require(affected, f"Unused condition {label}")
        spec = config["conditions"][label]
        phase = spec.get("phase", "start")
        for k in sorted(affected - done):
            approvals.setdefault(k, {})[label] = {"kind": spec["kind"], "phase": phase,
                                                  "met": spec["met"]}
            if not spec["met"]:
                missing.setdefault(k, []).append(label)
                if phase != "live":
                    reasons.setdefault(k, []).append(label)

    try:
        order = list(TopologicalSorter(deps).static_order())
    except CycleError as error:
        raise ValueError("Cycle " + " -> ".join(error.args[1])) from error
    ancestors = {}
    paths = {}
    remaining = {}
    for k in order:
        ancestors[k] = deps[k].union(*(ancestors[p] for p in deps[k]))
        if k in done:
            paths[k], remaining[k] = [], set()
            continue
        remaining[k] = {k}.union(*(remaining[p] for p in deps[k]))
        longest = max((paths[p] for p in deps[k]), key=lambda p: (len(p), p), default=[])
        paths[k] = longest + [k]

    scope = remaining[target]
    ready = {k for k in rows if rows[k][1] == "OPEN" and k not in reasons and deps[k] <= done}
    risks = {k for k in rows.keys() - done if "deep" in rows[k][2].lower()} | approvals.keys() | reasons.keys()
    impact = {}
    for k in sorted(risks):
        direct = {n for n in deps if k in deps[n]}
        downstream = {n for n in deps if k in ancestors[n]}
        impact[k] = dict(direct=sorted(direct), transitive_only=sorted(downstream - direct),
                         downstream=sorted(downstream), count=len(downstream),
                         independent_ready=sorted(ready - downstream - {k}))
    blockers = scope & (missing.keys() | reasons.keys())
    return dict(verdict="held" if blockers else "clear",
                reason="Resolve objective blockers" if blockers else "No recorded objective holds",
                target=target, objective_blockers=sorted(blockers), scope=sorted(scope),
                assumption="One unit per unfinished row. Ignore resource and approval delays.",
                critical_path=paths[target], board_held=sorted(held), complete=sorted(done),
                uncommitted=sorted(k for k in rows if rows[k][1] == "DONE"),
                deep_review=sorted(k for k in rows.keys() - done if "deep review" in rows[k][2].lower()),
                deep_build=sorted(k for k in rows.keys() - done if rows[k][2].lower().startswith("deep")),
                hold_risks=impact, conditions=approvals,
                in_progress=sorted(k for k in rows if rows[k][1] in {"IN PROGRESS", "IN FLIGHT"}), missing_conditions=missing,
                start_holds=reasons, ready=sorted(ready), objective_ready=sorted(ready & scope),
                blocked={k: sorted(deps[k] - done) for k in rows.keys() - done - ready},
                evidence={k: row[0] for k, row in rows.items()}, manifest=str(path))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    path = parser.parse_args().manifest
    try:
        result = plan(path)
    except (ValueError, OSError) as error:
        print(json.dumps(dict(verdict="invalid", reason=str(error), manifest=str(path))))
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return int(result["verdict"] == "held")


if __name__ == "__main__":
    raise SystemExit(main())
