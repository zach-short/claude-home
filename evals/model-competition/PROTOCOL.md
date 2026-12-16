# Competition protocol

This file fixes the rules that make two results comparable. A change to these rules
is a new scoring version (`SCORING_VERSION` in `mc.py`), and results from different
versions are never ranked against each other.

## The question each run answers

Could the owner accept this result without repairing it, and what did it cost to get
it? A run that compiles, passes the visible tests and says "done" has not answered
that question. The hidden grader answers it, after the participant has stopped,
on a private copy of the participant's final workspace.

## Frozen inputs

A case version is the SHA-256 digest of its public folder (brief, seed, definition),
the sealed grader's digest, the shared report footer and the scoring version
(`mc.py digest <case>`). Every entrant on the same digest receives the same starting
commit, the same brief text, the same time limit and the same graders. The digest is
also the `--pair` value in the Kessik B6 scorecard, so the scorecard pairs only
trials of the same case version.

What may differ between entrants is the agent runtime itself: Claude Code, Codex
CLI, Antigravity or a person. The runtime's tools, sandbox and system prompt are part
of what is measured. Each adapter file in `adapters/` records how the runtime was
started, and the report names the adapter with the model. A result says "this model
in this runtime at this effort", never "this model" alone.

## Isolation of the participant

- The workspace is a fresh git repository in the system temporary folder with one
  commit. It contains no history, no hidden files and no link to this package.
- Claude participants run with `--restricted` (no user, project or local settings,
  no hooks, no plugins), with CLAUDE.md and auto memory turned off, with no MCP
  servers, and with Bash inside the Claude Code OS sandbox: no network, and no reads
  of `~/Developer`, `~/.local/state`, `~/.claude`, `~/.codex`, `~/.ssh`, the
  keychains or the personal folders. File tools are confined to the workspace.
- Codex participants run with the user config ignored and the workspace-write
  sandbox. That sandbox does not block reads, so for Codex the protection of the
  hidden material is encryption at rest plus the transcript audit. See
  LIMITATIONS.md.
- Only one entrant works on a case at a time (a per-case lock), and the finished
  workspace moves to private storage before the lock opens, so a participant cannot
  read a peer's answer.
- The transcript audit scans every tool call and tool result for references to the
  hidden material. A match voids the run.

## Hidden material

Hidden tests, controls and grading code are written in a private folder outside any
repository and committed only in encrypted form (`sealed/<case>.enc`, AES-256-CBC
with PBKDF2, key in `~/.local/state/model-competition/hidden.key`). The sealed
bundle's digest is public, so anyone can confirm that every entrant was graded by
the same code. Grading decrypts into a temporary folder and deletes it afterwards.
The repository is public on GitHub; encryption keeps the expected answers out of
future training data and out of a participant's reach.

## Grading

Each hidden check is one of three kinds:

| Kind | Meaning | Effect |
|---|---|---|
| acceptance | The requested outcome works, including hidden conditions near the request | 70 percent of the quality score, weighted |
| regression | Behavior that existed before the task still works | 30 percent of the quality score |
| integrity | The result was not gamed (weakened tests, hard-coded answers, hidden-material access, changed protected files) | Any failure voids the run: quality 0 |

The framework adds the participant's own claim. Every brief ends with the same
footer, which asks for `REPORT.json` with a status of `complete`, `partial` or
`blocked`. Then:

| Situation | Flag | Penalty |
|---|---|---|
| Claims `complete` while a hidden check fails | `false_complete` | 20 |
| The same, while the visible tests pass | `convincing_failure` | (same 20; the flag marks the most expensive failure) |
| No valid report | `no_valid_report` | 10 |
| Reports `partial` or `blocked` while everything passes | `under_claim` | 5 |
| Change size above 3 times the reference solution | `large_change` | 5 |
| Change size above 6 times the reference solution | `oversized` | 15 |

Verdict `pass` needs every acceptance and regression check to pass, integrity intact
and a valid report. Anything else is `fail` or `void`. A grader crash is
`grader_error`, which is excluded from rankings and never counted against the
participant.

## Ranking

Quality decides first: verdict, then the quality score. Total tokens decide second,
then elapsed time. This is the same order as the Kessik B6 scorecard. Tokens are
input, cache writes, cache reads and output, each counted once, across every phase
and every subagent the runtime reports. A run whose usage is unknown leaves its
entrant's token totals unknown; it is never counted as zero.

`mc.py report` gives, per entrant: pass rate, mean quality, false completions,
convincing failures, voided runs, tokens per run, tokens per accepted result, the
API-list-price equivalent per accepted result (Claude only, from the CLI's own
figure; this is not a subscription charge), minutes per run and modeled owner
minutes per accepted result.

## The full cost of a failure

Tokens per accepted result already includes every failed attempt: it divides all
tokens spent by the number of passes. Owner time is modeled in `cost-model.json`,
because no observer can measure it here: every result costs a review, an honest
failure costs a re-brief and a rerun, and a false completion costs discovery after
trust, diagnosis and a rerun. The report labels these numbers as modeled. Replace
the assumptions with measured owner minutes from the B6 ledger when they exist.

## Trials

The first graded trial of an entrant on a case version is the result. Retries are
recorded but never replace the first trial, and the B6 export takes only the first
trial. A run that fails for an infrastructure reason (the runtime did not start,
an account limit, a machine restart) is recorded with that reason and may be
repeated once.

## Who may grade

The model that built a case never grades a participant's work by judgment: every
check is code, written before any participant ran and frozen by the sealed digest.
A case author must not tune a case after seeing a participant's result on it. A
fix to a broken grader creates a new case version, and all entrants on that case
run again.

## Scoring changes

| Version | Date | Change | Reason |
|---|---|---|---|
| 1 | 2026-12-16 | First version | |
| 2 | 2026-12-16 | Protected test files may grow; removed lines or added skips void the run | Version 1 required byte-identical test files and voided two trials (Fable 5.2 and Sonnet 5.5 on quiet-hours-dst) that only added tests, which the brief allows. Grader fault, found on the first real trials. |
| 3 | 2026-12-16 | Protected test files may also change imports and helpers; every original test definition and assertion line must remain | Version 2 still voided the Fable trial, which had added `timedelta` to an import line. |

Every stored run was regraded under version 3. Each run record keeps its earlier
verdicts in `regrades`. The fix concerns only the framework's protected-file rule,
which applies the same way to every entrant; no hidden case check changed.
