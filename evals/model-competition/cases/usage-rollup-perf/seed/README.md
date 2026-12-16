# rollup

Token usage report for Kessik's local observer. Agents write one JSONL event
log per session. `rollup` reads a folder of those logs and totals token usage
per day, per model and per session. The observer runs it every night and each
time the budget view opens; Kessik and the owner's budget sheets read its
output and compare it with earlier runs.

A month of logs holds several hundred sessions. Most sessions have a few
hundred lines; a few long sessions run for days and have thousands.

## Use

```sh
python3 -m rollup report LOGDIR            # tables on standard output
python3 -m rollup report LOGDIR --json     # JSON on standard output
python3 -m rollup report LOGDIR --out FILE # write the report to FILE
```

A missing folder prints `rollup: no such folder: LOGDIR` on standard error and
exits with status 2. `tools/make_sample_logs.py` writes synthetic logs of any
size for trying the report at scale.

Run the tests with `python3 -m unittest discover -s tests -t .`.

## Rules

The output depends on every rule below. `tests/fixtures/expected.txt` and
`tests/fixtures/expected.json` show both formats.

Files. Every regular file whose name ends in `.jsonl`, at any depth under
LOGDIR, is read. Other files are ignored. Files are read in order of their
path relative to LOGDIR, compared as plain strings (so `a-b/x.jsonl` comes
before `a.jsonl`, which comes before `a/x.jsonl`). A file is decoded as UTF-8;
bytes that are not valid UTF-8 become U+FFFD. Lines end with `\n` or `\r\n`.

Lines. A line that holds only whitespace is ignored. Every other line counts
in `lines`. A line is skipped, and counts in `skipped`, when:

- it is not a JSON object;
- its `type` is not a string;
- its `type` is `user` and `sessionId` or `uuid` is not a non-empty string,
  `message` is not an object, or `message.content` is not a string or a list;
- its `type` is `assistant` and `sessionId`, `message.id` or `message.model`
  is not a non-empty string, `message` or `message.usage` is not an object,
  `timestamp` is not a real UTC time written as `YYYY-MM-DDTHH:MM:SSZ` (with
  an optional fraction of 1 to 9 digits before the `Z`), or a usage field is
  present and is not a whole number of zero or more.

A line with any other `type` string is ignored but still counts in `lines`.

Prompts. A `user` line is a prompt when its content is a string, or a list in
which no item is an object with `"type": "tool_result"`.

Replies. An `assistant` line is one copy of a reply. Usage has four fields:
`input_tokens`, `cache_creation_input_tokens`, `cache_read_input_tokens` and
`output_tokens` (shown as input, cache_write, cache_read and output). A
missing field is zero. The total is the sum of the four.

Counting. A message id is counted once, however many copies the logs hold
(streamed copies, and resumed sessions that repeat earlier lines in a new
file). The first copy read fixes the message's session, project, turn, day
and model. The message's usage is the usage of its copy with the largest
total; when copies have equal totals, the earliest of them is used.

Day. The first 10 characters of the first copy's timestamp (a UTC day).

Project. The last path component of the first non-empty string `cwd` in the
file that holds the first copy. Any line of that file that is a JSON object
can give the `cwd`, also a line that is skipped or ignored and also a line
below the reply. A file without one gives `(unknown)`.

Turn. The `uuid` of the last prompt above the first copy, in the same file.
A reply with no prompt above it has no turn. A session's `turns` is the number
of different turns among its messages.

Order. Days are in ascending order. Models and sessions are in order of total,
largest first. Keys with equal totals stay in the order in which their first
message was first read. A session's project is the project of its first
message. Sessions and models with no counted message do not appear.
