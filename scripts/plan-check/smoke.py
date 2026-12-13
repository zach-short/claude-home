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
