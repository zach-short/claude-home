"""Board folders, statuses and rows."""
import os
from dataclasses import dataclass
from pathlib import Path

from .table import find_table

STATUSES = ("OPEN", "CLAIMED", "BUILT", "COMMITTED", "SUPERSEDED", "HELD", "SETTLED AS NO")
FINISHED = ("COMMITTED", "SUPERSEDED", "SETTLED AS NO")
BOARD_FILE = "BOARD.md"
ARCHIVE_FILE = "ARCHIVE.md"
ITEMS_DIR = "items"
ARCHIVE_ITEMS_DIR = os.path.join("archive", "items")


class BoardError(Exception):
    pass


def normalize_status(value):
    return value.strip().upper()


@dataclass
class Board:
    root: Path
    table: object
    archive: object

    @property
    def rows(self):
        return self.table.rows

    def item_path(self, row_id):
        return self.root / ITEMS_DIR / f"{row_id}.md"

    def archived_ids(self):
        if self.archive is None:
            return set()
        return {r.cells.get("id", "") for r in self.archive.rows}


def read_text(path):
    return Path(path).read_text(encoding="utf-8")


def load(root):
    root = Path(root)
    board_path = root / BOARD_FILE
    if not board_path.exists():
        raise BoardError(f"no {BOARD_FILE} in {root}")
    table = find_table(read_text(board_path))
    if table is None:
        raise BoardError(f"{BOARD_FILE} has no board table")
    archive_path = root / ARCHIVE_FILE
    archive = find_table(read_text(archive_path)) if archive_path.exists() else None
    return Board(root=root, table=table, archive=archive)
