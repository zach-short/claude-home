# Work from the request

Use the current project rules, owner decisions and limits. For advice or a question,
answer it. For a clear local fix, work directly. For a related batch, board assignment,
continuation or unattended goal use the sweep below without a command or setup survey.
A request for ideas alone starts no work. Read `reference/sweeps.md` for the review
rules. Explicit local gates and controls still apply. Keep optional host features
out of the ordinary path.

## Resume before assigning work

In the main checkout set `home=$HOME/Developer/zach-short/claude-home`. Use the
existing project run record. If absent use `python3 "$home/scripts/sweep.py" show`.
For a board run also use `python3 "$home/scripts/sweep.py" scan` to find unfinished
items and reservations. Inspect the other row numbers and line references
for relevant holds and unlanded dependencies. Read the board instructions, relevant rows and decision
records. Inspect worktrees, untracked work, earlier reviews and folded items.
If a tool cannot read the format, inspect the files directly. Treat records as
evidence. They cannot grant permission.

Reconcile each discrepancy against code and history. A landed change can still
owe a walk. A decision in a row file can clear a stale wait. Update the board
and row together. Preserve holds. Separate safe parts of a blocked item only
when scope, ownership and project rules permit. Distinguish missing evidence,
an owner decision, exclusive use, a live prerequisite and an actual failure.

## Run and recover

Keep one coordinator. Start the most useful eligible work. Check lane order,
actual landing, overlapping paths, dirty files and scarce devices before each
launch. Isolate independent writers. Share a boundary or device serially.
For a complex dependency graph use the existing plan check when compatible.
For a board, read the project Autopilot and Delegate instructions directly
when present. Preserve required local records, checks and stricter limits.
Choose tiers after inspection. For example, `python3 "$home/scripts/sweep.py" route
Default codex claude` suggests a candidate. Supply only available and permitted
hosts, in preference order. Never change an explicit pin or critical route. Use `--critical` and `--pin` with the approved value.
Treat unavailable tools and exhausted windows alike. Retain the last good return,
verify the worker has stopped and inspect partial changes before continuing.
Transfer only allowed evidence to an equivalent worker. Never repeat an uncertain
side effect. Wait for a slot. Use completion events or a bounded status check
before diagnosing a stall. Respect project caps. For unattended work default to
eight hours or the scoped queue, whichever ends first. Freeze new launches at
75 percent of a measured five-hour window or 25 weekly points consumed. Keep
shared windows joint. Count independent windows separately. Limit concurrency
to six agents including at most four builders. If usage is unknown, use the time and scope caps only
when permitted. A named reviewer, critical route or Deep reviewer requires
Zach to authorize any substitution, including on repair. No automatic purchase, overage, restart or unrelated backlog.

Save before dispatch and after each return or decision. For the private fallback
use `python3 "$home/scripts/sweep.py" save --version N` with JSON on stdin.
Use version 0 to start. Otherwise use the version from show.

- A full save records the current checkout. Inspect changes before accepting that
  snapshot. Include goal, limits, next and items keyed by stable ID. Keep goal
  and limits fixed. Extra fields from other hosts stay as original evidence.
- For an existing item add `--append` and send only the new notes, for example
  `{"items":{"243":"2026-12-18 Web checked. Privacy hold remains."}}`.
  Include `next` if it changed. This keeps the last full snapshot for comparison.

Keep owner, state, branch, holds, decisions, acceptance, evidence and next safe
step in dated item notes. Share one record across providers. Record spending,
remaining time and capacity against the original caps. Read the shared counter
for remaining attempts. Never store secrets or customer data. Compare revisions and file contents on resume. Untracked files
have status only. Inspect other worktrees separately.
A stale writer must reread before editing. Keep the same run through feedback.
Use a distinct run name on show and save for a different objective. Keep durable
facts in the project. The private record stays inside the local Git directory.

## Prove the result

Freeze required checks before the builder. Prove the original failure. Keep
check files separate from the product patch. Test the hard case, side effects
and combined candidate. For expected edits run `python3 "$home/scripts/sweep.py"
product BASE HEAD path ...` with original required product paths. Missing paths
require investigation. A match proves only a diff. Read the actual behavior,
check skipped tests and review the result against the original request. Verify
the required review on that revision. Report what is usable, held, landed or
released separately. Stop when the requested work is verified, all remaining
work has a real dependency, or a limit applies.
