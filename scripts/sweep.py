#!/usr/bin/env python3
"""Show live work and keep one private, revisioned checkpoint across Git worktrees."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROUTES = Path(__file__).resolve().parents[1] / "reference/routes.json"
HEADER = ["#", "Task", "Status", "Model", "Lane", "Waits on", "Files it owns"]


def git(*args):
    return subprocess.check_output(["git", *args], text=True).rstrip("\n")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def inventory(content, holds=None):
    active = False
    seen = set()
    for line, raw in enumerate(content.splitlines(), 1):
        text = raw.strip()
        cells = [s.strip() for s in re.split(r"(?<!\\)\|", text[1:-1] if text.endswith("|") else text[1:])]
        if cells == HEADER:
            active = True
            continue
        if not text.startswith("|"):
            require(not re.match(r"^\d+\s*\|", text), f"Inspect table syntax at line {line}")
            active = False
            continue
        if not active:
            require(not re.match(r"\|\s*\d", text), f"Unknown table at line {line}")
            continue
        if all(re.fullmatch(r":?-{3,}:?", s) for s in cells):
            continue
        # Old held rows may omit a column. Never infer runnable work from them.
        if len(cells) == 6 and cells[2].startswith("HELD"):
            cells.append("")
        require(len(cells) == len(HEADER) and cells[0].isdigit() and cells[0] not in seen,
                f"Inspect ambiguous board row at line {line}")
        seen.add(cells[0])
        status = cells[2].replace("`", "").upper()
        if re.match(r"^(DONE|COMMITTED|SETTLED AS NO|SUPERSEDED|HELD|WAITING ON OWNER)\b", status):
            if holds is not None and not status.startswith(("SETTLED AS NO", "SUPERSEDED")):
                holds.append((cells[0], line, cells[2].split()[0]))
            continue
        require(re.match(r"^(OPEN|IN FLIGHT|IN PROGRESS)\b", status),
                f"Inspect status at line {line}")
        yield dict(zip(HEADER, cells), line=line)
    require(seen, "No recognized board. Read the project record directly.")


def route(config, tier, providers, pin=None, critical=False):
    if (critical or tier == "Deep") and not pin:
        return {"hold": "confirm the existing critical assignment and supply its exact pin"}
    for provider in providers:
        model = config["routes"].get(provider, {}).get(tier)
        if model and (not pin or model == pin):
            return {"provider": provider, "candidate": model}
        # A pin can match a later available host, never a different model.
    return {"hold": "no matching approved route"}


def snapshot():
    root = Path(git("rev-parse", "--show-toplevel"))
    boards = [root / p for p in ("PASSOFF.md", "passoff/README.md") if (root / p).is_file()]
    return dict(head=git("rev-parse", "HEAD"),
                worktrees=git("worktree", "list", "--porcelain").splitlines(),
                dirty=git("status", "--porcelain").splitlines(),
                tracked=hashlib.sha256(subprocess.check_output(
                    ["git", "diff", "--no-ext-diff", "--no-textconv", "--binary", "HEAD"])).hexdigest(),
                boards={str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in boards})


def checkpoint(path, expected, current, update, append=False):
    lockfile = path.with_suffix(".lock")
    require(not path.is_symlink() and not lockfile.is_symlink(), "Invalid checkpoint link")
    with lockfile.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        old = json.loads(path.read_text()) if path.exists() else {"version": 0}
        if expected is None:
            return dict(old, changed=[k for k in current if old.get("snapshot", {}).get(k) != current[k]],
                        live=current)
        require(expected == old["version"], "Another writer updated this run. Read it again.")
        previous = old.get("record", {})
        require(isinstance(update, dict), "Use a JSON object")
        if append:
            require(previous and update.keys() <= {"items", "next"} and
                    isinstance(update.get("items"), dict) and update["items"],
                    "Append item notes and an optional next step to an existing run")
            # A worker note does not acknowledge concurrent changes to the board or checkout.
            current = old["snapshot"]
            items = previous["items"].copy()
            for key, note in update["items"].items():
                require(key in items and isinstance(note, str) and note.strip(),
                        "Use an existing item and a nonempty note")
                items[key] += "\n" + note
            update = dict(previous, items=items, next=update.get("next", previous["next"]))
        require(all(update.get(k) for k in ("goal", "limits", "next", "items")),
                "Need goal, limits, next and items")
        require(isinstance(update["items"], dict), "Use stable item IDs")
        # Preserve evidence left by hosts with additional record fields.
        for key in previous.keys() - {"items", "next", "goal", "limits"}:
            require(json.dumps(update.setdefault(key, previous[key]), sort_keys=True) ==
                    json.dumps(previous[key], sort_keys=True), f"Keep existing field {key}")
        require(not previous or (previous["goal"] == update["goal"] and
                previous["items"].keys() <= update["items"].keys()),
                "Keep the goal and prior items. Use a different run name for new scope.")
        require(all(isinstance(update[k], str) and update[k].strip()
                    for k in ("goal", "limits", "next")), "Use text for goal, limits and next")
        require(not previous or update["limits"] == previous["limits"], "Preserve original caps")
        for key, note in update["items"].items():
            prior = previous.get("items", {}).get(key, "")
            require(isinstance(note, str) and note.strip() and
                    (not prior or note == prior or note.startswith(prior + "\n")),
                    f"Append a dated change to item {key}. Keep prior evidence and holds.")
        result = dict(version=expected + 1, snapshot=current, record=update)
        with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False) as temp:
            json.dump(result, temp, indent=2)
            temp.flush()
            os.fsync(temp.fileno())
        os.replace(temp.name, path)
        return {"version": result["version"], "path": str(path)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("scan")
    for name in ("show", "save"):
        cmd = commands.add_parser(name)
        cmd.add_argument("run", nargs="?", default="active")
        if name == "save":
            cmd.add_argument("--append", action="store_true",
                             help="append to existing items without resending prior evidence")
            cmd.add_argument("--version", type=int, required=True)
    cmd = commands.add_parser("route")
    cmd.add_argument("tier", choices=["Light", "Mechanical", "Default", "Deep"])
    cmd.add_argument("providers", nargs="+")
    cmd.add_argument("--pin")
    cmd.add_argument("--critical", action="store_true")
    cmd = commands.add_parser("product")
    cmd.add_argument("base")
    cmd.add_argument("candidate")
    cmd.add_argument("paths", nargs="+")
    args = parser.parse_args()
    if args.action == "route":
        result = route(json.loads(ROUTES.read_text()), args.tier, args.providers,
                       args.pin, args.critical)
        print(json.dumps(result))
        return int("hold" in result)
    if args.action == "product":
        base, head = [git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}")
                      for ref in (args.base, args.candidate)]
        subprocess.run(["git", "merge-base", "--is-ancestor", base, head], check=True)
        changed = set(git("diff", "--no-renames", "--name-only", "-z", base, head).split("\0"))
        missing = sorted(set(args.paths) - changed)
        print(json.dumps(dict(candidate=head, missing=missing, behavior="unverified")))
        return int(bool(missing))
    os.chdir(git("rev-parse", "--show-toplevel"))
    current = snapshot()
    if args.action == "scan":
        for board in current["boards"]:
            holds = []
            rows = list(inventory(Path(board).read_text(), holds))
            print(json.dumps(dict(board=board, rows=rows, inspect_dependencies=holds),
                             ensure_ascii=False))
        require(current["boards"], "No known board. Read the project record directly.")
        return 0
    require(re.fullmatch("[a-zA-Z0-9_-]+", args.run), "Invalid run name")
    directory = Path(git("rev-parse", "--git-common-dir")).resolve() / "sweeps"
    if args.action == "show" and not directory.exists():
        print(json.dumps({"version": 0, "live": current}))
        return 0
    directory.mkdir(mode=0o700, exist_ok=True)
    require(not directory.is_symlink(), "Use a private local directory")
    result = checkpoint(directory / (args.run + ".json"), getattr(args, "version", None),
                        current, json.load(sys.stdin) if args.action == "save" else None,
                        append=getattr(args, "append", False))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Inspect manually: {error}")
