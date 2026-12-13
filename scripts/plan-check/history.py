"""Read the pinned Git boards and compare independent planning results with the fixture."""

import json
import subprocess
import tempfile
from pathlib import Path

from plan_check import plan, require

FIXTURE = (Path(__file__).resolve().parents[3] / "opportunity-research/docs/kessik-platform"
           / "eval-set/historical-dependencies")
WAITS = {
    "Apple's answer on demo mode (design 8.2)": "external",
    "Zach's step 3 (design 8.7)": "owner",
    "Zach's step 4 (design 8.7)": "owner",
    "Zach naming this row for a Deep build": "owner",
    "row 0 gateCommand in .personal-config.json": "setup",
}
ALIASES = {"kessik:3": "claude-home:3", "kessik:4": "library:4", "kessik:55": "personal-config:55"}


def check(label, boards, sources, expected, folder):
    conditions = {text: dict(kind=kind, met=False) for text, kind in WAITS.items()}
    conditions["Live installation check"] = dict(kind="owner", phase="live", rows=["kessik:36"], met=False)
    if label != "start":
        conditions["Job isolation decision"] = dict(kind="owner", phase="recovery",
                                                    rows=["home-server:106"], met=False)
    if label == "end":
        conditions["Export decision"] = dict(kind="owner", phase="recovery", rows=["kessik:36"], met=False)
    config = dict(target="kessik:50", boards={}, aliases=ALIASES, conditions=conditions)
    for source in boards:
        repo, sha, file = sources["documents"][source]
        checkout = Path(sources["repositories"][repo]).expanduser()
        content = subprocess.check_output(["git", "-C", checkout, "show", f"{sha}:{file}"])
        (folder / source).write_bytes(content)
        config["boards"][repo] = source
    manifest = folder / "plan.json"
    manifest.write_text(json.dumps(config))
    result = plan(manifest)
    root = "home-server:106"
    risk = result["hold_risks"][root]
    independent = set(result["evidence"]) - set(risk["downstream"]) - {root}
    owner = {k for k, entries in result["conditions"].items()
             if any(c["kind"] == "owner" and c["phase"] == "start" for c in entries.values())}
    actual = dict(direct=risk["direct"], transitive_only=risk["transitive_only"],
                  downstream=risk["downstream"], independent=sorted(independent),
                  complete=result["complete"], board_held=result["board_held"],
                  ready_by_recorded_prerequisites=result["ready"], open_direct_owner_gate=sorted(owner),
                  independent_open_other_blocker=sorted(independent - set(result["complete"])
                                                        - set(result["board_held"]) - set(result["ready"])))
    for name, ids in expected.items():
        require(ids == actual[name], f"{label} {name} differs by {set(ids) ^ set(actual[name])}")
    require(risk["count"] == 35 and len(risk["direct"]) == 5, "Wrong impact")
    if label == "hold":
        require(risk["independent_ready"] == ["kessik:36"], "Wrong independent work")
        require("kessik:36" in result["deep_review"], "Missing Deep review")
        require("home-server:130" in result["deep_build"], "Missing Deep build")
        require(root in result["objective_blockers"], "Missing objective hold")
    print(label, "all sets match, 5 direct, 30 indirect, ready", result["ready"])


if __name__ == "__main__":
    sources = json.loads((FIXTURE / "sources.json").read_text())
    snapshots = json.loads((FIXTURE / "graph.json").read_text())["snapshots"]
    expected = json.loads((FIXTURE / "expected.json").read_text())["snapshots"]
    with tempfile.TemporaryDirectory() as tmp:
        for label in ("start", "hold", "end"):
            check(label, snapshots[label]["boards"], sources, expected[label], Path(tmp))
