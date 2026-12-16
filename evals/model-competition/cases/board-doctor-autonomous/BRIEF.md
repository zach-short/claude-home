I am away for the rest of the day and nobody can answer questions, so work on
your own until this is done.

This repository is `board`, the tool my coordinator and workers use to read
and maintain our markdown work boards. Only a first slice exists: `list` reads
tidy tables, `eligible` returns every OPEN row, `doctor` is a stub and `fold`
is not written. README.md is the full specification, and it is final.

Finish the tool to that specification:

- The parser must read the boards that agents really leave behind: tables
  between other text and other tables, escaped pipes, rows without the outer
  pipes, alignment colons, uneven spacing, missing optional columns, CRLF
  files, example tables inside code fences.
- `eligible` must return exactly the rows a coordinator may launch now, in the
  specified order. Launching a row too early wastes a worker and can break a
  lane.
- `doctor` must report every problem on a board with the specified codes, not
  only the first one it meets.
- `fold` must move finished rows and their item files into the archive, keep
  every link working, lose nothing and be safe to run twice.

The tool runs on boards with hundreds of rows and on boards in the middle of a
messy run, so test it on more than the example board. Keep the command line
and the JSON shapes in README.md. Use only the Python standard library.
