"""Check the December 13 snapshots without changing either board."""

import json
import tempfile
import subprocess
from pathlib import Path

from history import ALIASES, WAITS
from plan_check import plan, read_board, require

root = Path(__file__).resolve().parents[3]
sources = {
    "kessik": (root / "kessik", "dadfb86c2b81421f85391f65dfd9295a4a8a94a6:PASSOFF.md"),
    "home-server": (root.parent / "home-server",
                    "11b6caf115b550937fe06237fb7ab460ff1686f5:passoff/README.md"),
}
with tempfile.TemporaryDirectory() as tmp:
    rows = {}
    boards = {}
    for repo, (checkout, ref) in sources.items():
        board = Path(tmp) / (repo + ".md")
        board.write_bytes(subprocess.check_output(["git", "-C", checkout, "show", ref]))
        boards[repo] = board.name
        rows.update(read_board(repo, board))
    require(rows["kessik:26"][1].startswith("HELD,"), "Expected a dated hold")
    require(rows["kessik:80"][1] == "DONE", "Expected a dated completion")
    require("67 (JobsView.swift part)" in rows["kessik:90"][3], "Unexpected row 90 wait")
    conditions = {text: dict(kind=kind, met=False) for text, kind in WAITS.items()}
    del conditions["Zach naming this row for a Deep build"]
    for wait in ["proof P7 (step 2 of this row)", "proofs P10 and P11 (gates of this row)",
                 "proofs P7", "P12", "P14", "Zach's word that on-device speech quality is too low (owner's call)",
                 "- (the owner's root install step before any class turns on)"]:
        conditions[wait] = dict(kind="owner" if "owner" in wait else "setup", met=False)
    path = Path(tmp) / "plan.json"
    path.write_text(json.dumps(dict(boards=boards, target="kessik:90", aliases=ALIASES,
                                    conditions=conditions)))
    try:
        plan(path)
    except ValueError as error:
        require("Unresolved dependency home-server:102" in str(error), str(error))
        print(len(rows), "rows read. Expected refusal:", error)
    else:
        raise ValueError("Expected a missing reference")

    checkout, ref = sources["home-server"]
    revision, board = ref.split(":")
    archive = dict(checkout=str(checkout), revision=revision, board=board,
                   before="b6b60a8b37d72f7b0c2c0b277f5137b12b6252a4")
    config = dict(boards=boards, target="kessik:90", aliases=ALIASES, conditions=conditions,
                  archives={"home-server": archive})
    path.write_text(json.dumps(config))
    result = plan(path)
    ids = {101, 102, 105, 106, 130, 139, 160, 165, 174, 187, 193, 199, 200, 201}
    require(result["folded"].keys() == {f"home-server:{i}" for i in ids}, "Wrong archive rows")
    require(sum(len(v["dependents"]) for v in result["folded"].values()) == 28, "Wrong edge count")
    require(result["verdict"] == "held" and "home-server:173" in result["board_held"]
            and "kessik:102" in result["uncommitted"] and "kessik:67" in result["blocked"]["kessik:90"],
            "Lost hold, status or dependency")
    print(result["verdict"], result["objective_blockers"], result["critical_path"])
    print("Verified 14 folded rows covering 28 references")
    boards_path = Path(tmp) / boards["home-server"]
    boards_path.write_bytes(boards_path.read_bytes() + b"\n")
    try:
        plan(path)
    except ValueError as error:
        require("Active snapshot mismatch" in str(error), str(error))
    else:
        raise ValueError("Accepted changed board")
