# Check a plan before a run

Use Python 3.9 or later. Run `python3 -B plan_check.py plan.json` in this directory.
The command reads local files and prints JSON. It cannot start work or change a hold.
Keep the manifest and the report in private run storage. The report contains local paths
and can contain questions for the owner.

## Choose the objective

Set `target` to the one row that completes the objective. List every board needed to
resolve the snapshots. Paths are relative to the manifest unless absolute. For example,
a run that needs a service change before an app change can use this manifest.

```json
{
  "target": "app:9",
  "boards": {"app": "PASSOFF.md", "service": "service/passoff/README.md"},
  "conditions": {
    "Data use decision": {"kind": "owner", "rows": ["service:2"], "met": false},
    "Phone check": {"kind": "external", "phase": "live", "rows": ["app:9"], "met": false}
  }
}
```

Use the seven board columns in this order. Each row occupies one line.
For the example, put row 9 on the app board and row 2 under the same header on the service board.

```text
| # | Task | Status | Model | Lane | Waits on | Files it owns |
|---|------|--------|-------|------|----------|---------------|
| 9 | Show result | OPEN | Default | A | service:2 | Result.swift |
| 2 | Return result | OPEN | Default | B | - | result.py |
```

A blank wait or a dash means no prerequisite. Separate waits with commas. Use a local
number, a qualified ID or a board path ending in `repo/PASSOFF.md item 3` or
`repo/passoff/README.md item 3`. A wait such as `67 (JobsView.swift part)` or
`205 (shared files)` waits for the whole row. The board has no separate completion
record for a file. Supply optional `aliases` such as `{"app:3": "tools:3"}` when a board
lists work owned by another repository. Numeric waits always use the original board.

Use `holds` to map qualified IDs to open questions or other reasons to stop.
Record every required decision in `conditions`. Use a descriptive label, a Boolean
`met` and a kind of `owner`, `sensitive`, `external` or `setup`. Attach a condition
to canonical `rows` or use its exact label in the wait cell. A label in a wait cell
always applies at the start. The default phase is `start`. Use `recovery` for a decision
needed to resolve a hold. A `live` check permits offline work while it remains pending.
A recorded answer never clears a separate board hold. The caller must verify decisions.
The script lists Deep assignments in `deep_build` and reviews in `deep_review`.
Both are possible holds and appear separately from board readiness. It cannot infer
approval requirements from a title or check private records.

## Read the result

Exit 0 means no recorded blocker prevents the objective. Exit 1 means an objective
row needs attention. Exit 2 rejects invalid input, including cycles, unknown waits,
missing rows and unsupported statuses. Supply complete snapshots even for closed rows.
The script never assumes a missing row landed.

`scope` contains the unfinished prerequisites and target. The critical path counts each
unfinished row once per path. It picks the lexicographically last path on a tie.
Owner delays, file conflicts and lane or worker limits are outside this estimate.
`objective_blockers` includes every branch in scope. `objective_ready` lists eligible
rows in that scope. The board-wide `ready` list and `independent_ready` for each risk
show other work for planning only. A clear result grants no permission to launch.

Only a dated `COMMITTED` status with a hash satisfies a dependency. Dated `DONE`
means closed with a commit still pending. Dated holds retain their reasons.
`IN FLIGHT` and `IN PROGRESS` cannot start again. The script holds annotated open
rows, superseded rows and rows waiting on the owner for review. It never redirects a
dependency to a replacement. `blocked` lists each unavailable unfinished row and its
unlanded prerequisites. Check `start_holds`, `in_progress` and `missing_conditions`
for other causes. `evidence` maps row IDs to board lines.

## Check the implementation

```sh
python3 -B test_plan.py
python3 -B history.py
python3 -B smoke.py
```

The unit tests use temporary boards. The historical comparison needs the adjacent
opportunity-research checkout and both local repositories in its
`eval-set/historical-dependencies/sources.json`. It reads each board pair with
`git show`, uses the fixture snapshot names to select commits and compares all nine
sets of IDs with `expected.json` at each checkpoint. The test uses Kessik 50 as a
sample objective downstream of home-server 106. It obtains edges from Markdown.
The separate smoke check reads the December 13 snapshots pinned in `smoke.py`. It expects a refusal
because Kessik references home-server 102 and that row is absent.

## Verify folded prerequisites

When a repository removes finished rows from its board, supply a local Git checkout
and two full commit IDs under the optional `archives` field. The checkout directory
name must match the board ID. For example, with the manifest in the directory
that contains the home-server checkout, add this field to the manifest.

```json
{
  "archives": {
    "home-server": {
      "checkout": "home-server",
      "board": "passoff/README.md",
      "before": "b6b60a8b37d72f7b0c2c0b277f5137b12b6252a4",
      "revision": "11b6caf115b550937fe06237fb7ab460ff1686f5"
    }
  }
}
```

The board file supplied under `boards` must match the Git blob at `revision` byte
for byte. The same path at `before` supplies the pre-fold record. Choose the last
board before the fold. C1 verifies ancestry and the board contents. It does not
check intervening changes for a reopened task or inspect the code diff.

C1 checks only missing prerequisites. Each needs a dated `COMMITTED` entry for the
same repository and an unambiguous commit reachable from the earlier revision.
The earlier revision must be an ancestor of the later revision. A verified row
ends that dependency branch. C1 reports its full commit, source line, revision
and dependent IDs under `folded`. The active board keeps precedence for every
row it contains. This option reads local Git objects and disables lazy fetching.

The second pass in `smoke.py` uses this evidence to resolve 28 waits on 14 rows.
Kessik 90 still waits for Kessik 67. Its objective includes home-server 173, held
for the signed P5 start. The test treats the gate command on 107 and the owner
installation step on 205 as pending. Home-server 205, 217 and 227 and Kessik 59, 60
and 80 have dated `DONE` records. None of these records proves a commit.
The last check changes a temporary board copy and requires rejection.
