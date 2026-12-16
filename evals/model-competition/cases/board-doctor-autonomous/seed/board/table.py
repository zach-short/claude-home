"""Find the board table in a markdown file and read its rows."""
from dataclasses import dataclass, field

KNOWN_COLUMNS = ("id", "lane", "title", "status", "model", "owner", "depends", "priority")
ALIASES = {"depends-on": "depends"}


@dataclass
class Row:
    line: int          # 1-based line number in the file
    cells: dict        # column name -> cell value


@dataclass
class Table:
    columns: list
    header_line: int
    rows: list = field(default_factory=list)


def column_name(header):
    name = header.strip().lower().replace(" ", "-").replace("_", "-")
    return ALIASES.get(name, name)


def split_cells(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [cell.strip() for cell in line.split("|")]


def is_alignment(line):
    return line.startswith("|") and set(line.replace("|", "").strip()) <= set("-: ")


def find_table(text):
    """Return the board table in text, or None.

    TODO: this only handles the tidy tables that `board` writes itself.
    """
    lines = text.split("\n")
    for i, line in enumerate(lines[:-1]):
        if not line.startswith("|") or not is_alignment(lines[i + 1]):
            continue
        columns = [column_name(c) for c in split_cells(line)]
        if "id" not in columns or "status" not in columns:
            continue
        table = Table(columns=columns, header_line=i + 1)
        for j in range(i + 2, len(lines)):
            if not lines[j].startswith("|"):
                break
            table.rows.append(Row(line=j + 1, cells=dict(zip(columns, split_cells(lines[j])))))
        return table
    return None
