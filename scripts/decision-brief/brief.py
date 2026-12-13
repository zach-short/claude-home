"""Build a local or cloud task brief from a pinned decision directory."""

import argparse
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

TASK = {"role", "goal", "row", "contract", "facts", "excluded", "repo", "paths",
        "privacy", "cloud_allowed", "as_of", "inventory"}
PROFILE = {"id", "topic", "statement", "scope", "status", "strength", "check", "source",
           "confirmed", "decided_by", "privacy", "shareable", "replaces", "expires"}
ID = r"[A-Za-z0-9][A-Za-z0-9_.-]*"


class Refusal(Exception):
    pass


def require(ok, reason="Invalid input"):
    if not ok:
        raise Refusal(reason)


def unique(pairs):
    result = {}
    for name, value in pairs:
        require(name not in result, "Duplicate field")
        result[name] = value
    return result


def load(data, fields):
    record = json.loads(data.decode("utf-8"), object_pairs_hook=unique)
    require(isinstance(record, dict) and record.keys() == fields, "Invalid fields")
    return record


def text(value):
    return isinstance(value, str) and value.strip() == value and value and value.isprintable()


def identifier(value):
    return text(value) and re.fullmatch(ID, value)


def day(value):
    require(text(value) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value))
    return date.fromisoformat(value)


def paths(values, scope=False):
    require(isinstance(values, list) and values, "Missing paths")
    if scope and values == ["*"]:
        return
    for item in values:
        require(text(item) and "\\" not in item and "*" not in item
                and all(part not in ("", ".", "..") for part in item.split("/")), "Invalid path")
    require(len(values) == len(set(values)), "Duplicate path")


def privacy(record, field):
    require(record["privacy"] in ("private", "project", "public") and type(record[field]) is bool,
            "Invalid privacy class or permission")
    require(record["privacy"] != "private" or not record[field], "Conflicting privacy rules")


def validate_task(task):
    require(task["role"] in ("plan", "build", "check", "review", "decide", "report"))
    require(identifier(task["repo"]) and all(text(task[k]) for k in ("goal", "row", "contract")))
    for key in ("facts", "excluded"):
        require(isinstance(task[key], list) and all(text(v) for v in task[key]))
    paths(task["paths"])
    privacy(task, "cloud_allowed")
    require(isinstance(task["inventory"], dict) and task["inventory"], "Missing decision inventory")
    for name, digest in task["inventory"].items():
        require(identifier(name) and text(digest) and re.fullmatch("[0-9a-f]{64}", digest))
    return day(task["as_of"])


def validate_profile(item, name, today):
    require(item["id"] == name and identifier(item["topic"]), "Profile identity mismatch")
    require(text(item["statement"]) and text(item["source"]) and text(item["decided_by"]))
    require(item["check"] is None or text(item["check"]))
    require(item["status"] in ("draft", "confirmed", "retired"))
    require(item["strength"] in ("rule", "default", "taste"))
    require(item["replaces"] is None or identifier(item["replaces"]))
    privacy(item, "shareable")
    scope = item["scope"]
    require(isinstance(scope, dict) and scope.keys() == {"repo", "paths"})
    require(identifier(scope["repo"]) or scope["repo"] == "*")
    paths(scope["paths"], scope=True)
    scope["paths"].sort()
    if item["status"] == "draft":
        require(item["confirmed"] is None and item["expires"] is None and item["replaces"] is None)
    else:
        confirmed = day(item["confirmed"])
        require(confirmed <= today, "Future confirmation")
        if item["expires"] is not None:
            require(day(item["expires"]) > confirmed, "Invalid expiration")


def catalog(directory, inventory, today):
    require(directory.is_dir() and not directory.is_symlink(), "Invalid decision directory")
    require({p.name for p in directory.iterdir()} == {i + ".json" for i in inventory},
            "Decision inventory mismatch")
    records = {}
    for name in sorted(inventory):
        path = directory / (name + ".json")
        require(path.is_file() and not path.is_symlink(), "Invalid decision file")
        data = path.read_bytes()
        require(hashlib.sha256(data).hexdigest() == inventory[name], "Decision revision mismatch")
        item = load(data, PROFILE)
        validate_profile(item, name, today)
        records[name] = item
    replaced = set()
    for item in records.values():
        previous = item["replaces"]
        if previous is None:
            continue
        old = records.get(previous)
        require(old is not None and old["status"] != "draft" and previous not in replaced
                and item["topic"] == old["topic"] and item["scope"] == old["scope"]
                and item["confirmed"] >= old["confirmed"], "Invalid replacement")
        replaced.add(previous)
        seen = {item["id"]}
        while previous is not None:
            require(previous not in seen and previous in records, "Invalid decision chain")
            seen.add(previous)
            previous = records[previous]["replaces"]
    return [r for key, r in records.items() if key not in replaced and r["status"] == "confirmed"]


def matches(scope, task):
    return scope["repo"] in ("*", task["repo"]) and any(
        prefix == "*" or path == prefix or path.startswith(prefix + "/")
        for prefix in scope["paths"] for path in task["paths"])


def render(task, decisions):
    lines = ["# Task brief", "", f"Role {task['role']}", "", "## Goal", "", task["goal"],
             "", "## Row", "", task["row"], "", "Repository " + task["repo"], ""]
    lines.extend("- " + path for path in sorted(task["paths"]))
    lines.extend(["", "## Contract", "", task["contract"], "", "## Confirmed decisions", "",
                  "Apply each rule. Do not propose a conflicting item or repeat a settled question.",
                  "Give a reason for any exception to a default. Ask about taste if unsure."])
    if not decisions:
        lines.extend(["", "No matching decisions."])
    for item in decisions:
        lines.extend(["", f"### {item['id']} ({item['strength']})", "", item["statement"],
                      "", "Check " + (item["check"] or "needs the owner's eye")])
    for heading, field in (("Facts", "facts"), ("Out of scope", "excluded")):
        lines.extend(["", "## " + heading, ""])
        lines.extend("- " + entry for entry in task[field] or ["None."])
    return "\n".join(lines) + "\n"


def build(task_file, directory, destination):
    return build_task(load(task_file.read_bytes(), TASK), directory, destination)


def build_task(task, directory, destination):
    """Apply the same checks to a task already read by a project caller."""
    require(destination in ("local", "cloud"), "Unknown destination")
    require(isinstance(task, dict) and task.keys() == TASK, "Invalid fields")
    today = validate_task(task)
    if destination == "cloud":
        require(task["cloud_allowed"], "Local processing required")
    active = catalog(directory, task["inventory"], today)
    decisions = [record for record in active if matches(record["scope"], task)]
    if destination == "cloud":
        require(all(d["shareable"] for d in decisions), "Local processing required")
    require(len({d["topic"] for d in decisions}) == len(decisions), "Conflicting decisions")
    require(all(d["expires"] is None or day(d["expires"]) > today for d in decisions),
            "Expired decision")
    return render(task, decisions)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", type=Path)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--destination", required=True, choices=("local", "cloud"))
    args = parser.parse_args()
    try:
        brief = build(args.task, args.directory, args.destination)
    except (Refusal, ValueError, OSError, RecursionError) as error:
        reason = str(error) if isinstance(error, Refusal) else "Invalid or unreadable input"
        print(json.dumps(dict(verdict="refused", reason=reason)), file=sys.stderr)
        return 2
    sys.stdout.buffer.write(brief.encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
