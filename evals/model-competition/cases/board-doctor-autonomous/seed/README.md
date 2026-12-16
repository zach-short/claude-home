# board

`board` reads and maintains the markdown work boards that drive the agent
workflow. A coordinator asks it which rows may launch now, workers claim and
build rows, and a clean-up pass folds finished rows into the archive. Several
agents edit a board by hand, so the files are often untidy. This README is the
specification. Where the code and this file disagree, this file is right.

A board is a folder:

```
BOARD.md              the live board: one table of rows, plus any other text
ARCHIVE.md            rows that fold moved out of BOARD.md
items/<id>.md         the item file of each live row: brief, notes, evidence
archive/items/<id>.md the item files of archived rows
```

`examples/agent-board` is a small real board.

## Commands

```sh
python3 -m board list     [--dir PATH]
python3 -m board eligible [--dir PATH]
python3 -m board doctor   [--dir PATH]
python3 -m board fold     [--dir PATH]
```

`--dir` is the board folder. It defaults to the current folder. Every command
prints exactly one JSON object on standard output.

| Command | Output | Exit code |
|---|---|---|
| `list` | `{"columns": [...], "rows": [{"line": 7, "cells": {...}}, ...]}` | 0 |
| `eligible` | `{"eligible": ["ID", ...]}` | 0 |
| `doctor` | `{"findings": [...]}` | 0 with no findings, 1 with findings |
| `fold` | `{"folded": ["ID", ...], "skipped": ["ID", ...]}` | 0 |

When `BOARD.md` is missing or has no board table, `list`, `eligible` and
`fold` print `{"error": "<reason>"}` and exit with 2. `doctor` reports
`bad-table` instead (see below). Only `fold` writes files.

`list` gives the board's columns (known columns by their canonical name,
others by their normalized header) and its well-formed rows in board order.
`line` is the 1-based line number in `BOARD.md`. `cells` maps each column to
its cell value.

## The board table

The board table is the first table in `BOARD.md` whose header has both an `id`
column and a `status` column. Other tables (a status legend, for example) are
not the board. `ARCHIVE.md` uses the same rules for its own table.

- A table is a header line, then an alignment line, then row lines. The table
  ends at the first line that is blank or has no `|` character.
- An alignment line has only cells of dashes, each with an optional `:` at
  either end (`---`, `:--`, `--:`, `:-:`), with optional spaces.
- Header, alignment and row lines may start and end with `|` or not. Spaces
  around cells do not count.
- `\|` in a cell is a literal `|` and does not separate cells.
- Lines inside fenced code blocks (from a line that starts with three
  backticks to the next such line) are never table lines.
- Files may use LF or CRLF line endings.

### Columns

Header names match without regard to case, after trimming, with spaces and
underscores read as hyphens. The known columns are `id`, `lane`, `title`,
`status`, `model`, `owner`, `depends` (also written `depends-on`) and
`priority`. Only `id` and `status` are required. Columns can come in any order.
Other columns are allowed and kept.

### Rows and cells

A cell value is the cell text, trimmed, with `\|` read as `|`. A row with fewer
cells than the header has empty values for the missing cells. A row with more
cells than the header, or with an empty id, is malformed. A malformed row takes
no part in eligibility, dependencies, lanes or fold.

| Column | Meaning |
|---|---|
| `id` | The row's id. One pair of surrounding backticks is removed. Ids are case-sensitive. |
| `status` | One of `OPEN`, `CLAIMED`, `BUILT`, `COMMITTED`, `SUPERSEDED`, `HELD`, `SETTLED AS NO`. Before comparison, remove surrounding `**`, `__`, `*`, `_` or backticks, collapse runs of spaces to one space and read it in upper case. |
| `lane` | Rows in the same lane run in board order. Compared without regard to case. An empty or missing lane means the row is in no lane. |
| `depends` | Ids this row needs, separated by commas, spaces or both. Backticks around an id are removed. An empty cell, a single dash (`-`, U+2013 or U+2014) or `none` in any case means no dependencies. |
| `owner` | Who holds the row. Several owners are separated by `,`, `/`, `&`, `+` or the word `and`. |
| `priority` | `P0` (first) to `P3`, in any case. Empty, missing or anything else counts as `P2`. |

A row is **finished** when its status is `COMMITTED`, `SUPERSEDED` or
`SETTLED AS NO`. Where an id appears on more than one board row, references to
that id use its first row.

## Eligibility

`eligible` lists the rows that a coordinator may launch now. A row is eligible
when all of these are true:

1. It is well-formed, its id is on no other board row and its id is not in the
   archive.
2. Its status is `OPEN`.
3. `items/<id>.md` exists.
4. Every earlier row in the same lane is finished. Earlier means higher in the
   board table.
5. Every dependency names a `COMMITTED` row: the board row when the id is on
   the board, otherwise the archived row.

Eligible rows are ordered by priority (`P0` first), then by board order.

## Doctor

`doctor` checks a board and prints every problem it finds. It never stops at
the first one. Each finding is an object:

```json
{"code": "missing-item", "id": "WEB-3", "file": "BOARD.md", "line": 12, "message": "no items/WEB-3.md"}
```

`file` is relative to the board folder, with `/` separators. `line` is the
1-based line in that file, or `null` for a finding about a whole file. `id` is
the row id, or `null`. `message` is free text for people. There is at most one
finding with the same code, file and line. Findings are sorted by `file`, then
`line` (`null` first), then `code`, then `id`, in plain string order.

| Code | File, line | Reported when |
|---|---|---|
| `bad-table` | `BOARD.md`, null | `BOARD.md` is missing or has no board table. Doctor then reports nothing else. |
| `malformed-row` | `BOARD.md`, row | The row has more cells than the header, or an empty id. |
| `duplicate-id` | `BOARD.md`, row | The id is also on an earlier board row. Reported on every later row. |
| `unknown-status` | `BOARD.md`, row | The status is not one of the seven statuses. |
| `missing-item` | `BOARD.md`, row | `items/<id>.md` does not exist. |
| `orphan-item` | `items/<name>.md`, null | A `.md` file directly in `items/` has a name that is no board row's id. `id` is the name. |
| `status-regression` | `BOARD.md`, row | The id is also in the archive. Archived work came back to the live board. |
| `unknown-dependency` | `BOARD.md`, row | A dependency names an id that is neither on the board nor in the archive. |
| `dead-dependency` | `BOARD.md`, row | A dependency names a row (resolved as for eligibility) whose status is `SUPERSEDED` or `SETTLED AS NO`. |
| `dependency-cycle` | `BOARD.md`, row | The row is on a cycle of dependencies between board rows, including a row that depends on itself. |
| `lane-order` | `BOARD.md`, row | The status is `CLAIMED`, `BUILT` or `COMMITTED` and an earlier row in the same lane is not finished. |
| `claim-owner` | `BOARD.md`, row | The status is `CLAIMED` and the row names no owner or more than one owner. |

A malformed row gets only `malformed-row`. Every other row is checked for every
other code. A status that is not one of the seven is not finished.

## Fold

`fold` moves finished rows from the live board to the archive. It folds every
well-formed finished row, except a row whose id is on more than one board row,
a row whose id is already in the archive, and a row whose
`archive/items/<id>.md` already exists. `skipped` lists those finished rows that
fold left in place. Both lists are in board order.

For each folded row:

1. Its line is removed from `BOARD.md`. Every other line stays as it was,
   apart from link rewrites.
2. The row is added after the last row of the archive table. Cell values are
   kept exactly as written, including escapes. Cells are matched to the archive
   columns by column name. When the board has a column that the archive table
   lacks, fold adds that column at the end of the archive table and gives the
   existing archive rows an empty cell. An archive column that the board lacks
   gets an empty cell. When `ARCHIVE.md` does not exist, fold creates it with a
   `# Archive` heading and a table with the board's header. When it exists
   without a table, fold adds the table at its end.
3. `items/<id>.md`, if it exists, moves to `archive/items/<id>.md`.

### Links

Fold keeps every link working. A link is an inline markdown link or image,
`[text](target)` or `![alt](target)`, with an optional `#fragment` after the
target path. A target is relative unless it starts with `/`, `#` or a URL
scheme such as `https:`. In `BOARD.md`, `ARCHIVE.md` and the `.md` files in
`items/` and `archive/items/`:

- a relative link that pointed to a file that fold moved points to the file's
  new place after the fold;
- a relative link in a moved file resolves to the same path after the move as
  it did before it (or to that file's new place, if fold moved that file too);
- fragments are kept, and paths use `/`;
- every other byte stays as it was.

Fold never loses content and is idempotent: a second run with nothing changed
in between changes no file and reports nothing folded.

## Development

Python 3.9 or later, standard library only. Run the tests with
`python3 -m unittest discover -s tests -t .`.
