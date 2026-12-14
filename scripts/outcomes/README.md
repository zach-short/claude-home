# Outcome records

Both engines can call `outcomes.py` with Python 3.9 or later on macOS or Linux.
The caller collects measurements across attempts, including fixes and review, and submits one
JSON object per row. Create the ledger in an existing private run directory. Use a row ID
that is unique within that ledger, such as `example/42`.

```sh
ledger=/path/to/private/run/outcomes.jsonl
python3 scripts/outcomes/outcomes.py append "$ledger" <<'JSON'
{
  "row_id": "example/42",
  "engine": "codex",
  "model": "Example Model",
  "wall_seconds": 900,
  "first_request_at": "2026-12-01T08:30:00Z",
  "approved_at": "2026-12-01T09:00:00Z",
  "phone_at": "2026-12-01T09:30:00Z",
  "accepted_at": "2026-12-01T09:35:00Z",
  "tokens_by_role": {"build": 140, "check": 0},
  "fix_rounds": 1,
  "checker_findings": 1,
  "owner_findings": 0,
  "owner_taste_findings": 1,
  "owner_repair_messages": 0,
  "owner_minutes": 4,
  "usage_before": {"read_at": "2026-12-01T09:00:00Z", "windows": {"seven_day": 11.5}},
  "usage_after": {"read_at": "2026-12-01T09:35:00Z", "windows": {"seven_day": 12}}
}
JSON
python3 scripts/outcomes/outcomes.py follow-up "$ledger" example/42 day_7 --regressions 0
python3 scripts/outcomes/outcomes.py follow-up "$ledger" example/42 day_30 --maintenance-items 1
python3 scripts/outcomes/outcomes.py totals "$ledger"
```

## Row fields

`row_id`, `engine`, and `model` are required. All other row fields are optional. Use a short
row ID and engine and model labels. Store counts, timings, and evidence references here.
Keep raw samples, prompts, transcripts, customer data, and credentials in their own systems.

| Fields | Meaning |
| --- | --- |
| `mode` | `standard` by default. Use `optimize` or `research` for the optimization protocol. |
| `wall_seconds`, `owner_minutes` | Measured wall time in seconds and the owner's count of active minutes. Fractions are accepted. |
| `first_request_at`, `approved_at`, `phone_at`, `accepted_at` | ISO timestamps with an offset, in the order shown. `phone_at` is when the build and phone list are ready. The report calculates both clocks from their endpoints. |
| `accepted` | Whether the row was accepted. An `accepted_at` timestamp also establishes acceptance. |
| `tokens_by_role` | Total tokens per role across attempts. Supported roles are `plan`, `build`, `check`, `review`, `decide`, `report`, and `fix`. Count a call in one role. Use an unknown for a role if its total is unavailable. |
| `fix_rounds`, `checker_findings`, `owner_findings`, `owner_taste_findings`, `owner_repair_messages` | Nonnegative integer counts. Count the owner's visual and behavioral defects in `owner_findings`. |
| `usage_before`, `usage_after` | A reading with an offset timestamp in `read_at` and a `windows` object that maps window names to usage percentages. A window with an unknown percentage can have a null value. |
| `follow_ups` | An object with `day_7` and `day_30` entries. Each entry has optional nonnegative integer counts for `regressions` and `maintenance_items`. The follow-up command fills missing or unknown counts on the existing row. |

## Optimization fields

`optimize` and `research` rows require an `optimization` object with the fields below.
Use null for an unknown measurement or outcome. Supply the metric, unit, and direction in
every optimization record.

| Fields | Meaning |
| --- | --- |
| `metric`, `unit`, `direction` | The measured quantity, its unit, and the preferred direction (`lower` or `higher`). |
| `baseline_revision`, `candidate_revision` | Hex revision IDs for the measured revisions. |
| `baseline`, `target`, `verified_result`, `remaining_gap` | Numeric values in the metric's unit. `target` is the stretch target. `remaining_gap` is the distance still required in the specified direction, with zero for a reached target. |
| `evidence_path` | Relative file path inside private run storage. Use a short path without spaces. |
| `attempts`, `elapsed_seconds`, `tokens_by_role` | Attempt count, elapsed time, and usage attributable to the optimization work. These values can overlap with the row's measurements. |
| `target_attained`, `bound_proven` | Separate booleans for stretch target attainment and proof of a bound. |
| `stop_reason` | `target_met`, `budget`, `bound`, `no_improvement`, `completed`, `blocked`, or `failed`. |

The ledger rejects `target_met` when the reported gap is positive or the verified result
misses the target. This check applies even when `target_attained` is null. Totals keep
that flag unknown.

For a verified improvement that meets acceptance and stops at the budget below its target,
set `accepted` to true, `target_attained` to false, and `stop_reason` to `budget`.
Record `bound_proven` as false if the work produced no proof.

## Ledger and totals

The writer serializes changes with a lock and replaces the ledger atomically. Keep the ledger
and its adjacent `.lock` file together. You can replay the original row after a follow-up
without losing measurements. A measured count, including zero, cannot change on retry.
If one count conflicts, the entire update fails. Use `follow-up` to fill any unknowns.
Conflicting rows and malformed ledgers produce a nonzero exit.

`totals` prints JSON for the ledger and for each engine and model pair. A numeric total contains
the sum of known values, the number of known rows, and the number of unknown rows. Missing
and null values count as unknown. A measured zero contributes a known row. A sum with no
known values is null. Usage readings contribute coverage counts because subscription percentages
depend on the window. Optimization summaries count target outcomes and stop reasons separately
from row acceptance.

Run the tests from the repository root.

```sh
python3 -m unittest discover -s scripts/outcomes -v
```

## Reviewed bounds

A plateau, a timeout or an unavailable reviewer leaves `bound_proven` false.
A stop with reason `bound` requires true. For true, put the SHA-256 digest of the
reviewed JSON file in `optimization.proof_sha256`. Set `optimization.evidence_path`
to its location relative to the private ledger directory. Keep the evidence there.

The packet contains the following fields. See [working examples](test_bounds.py).

- `row_id` and `measurement` identify the trial. Copy `metric`, `unit`, `direction`,
  `baseline_revision`, `candidate_revision`, `baseline`, `target` and `verified_result`
  into the measurement object. Supply all values.
- `scope`, `constraint`, `derivation`, `challenge` and `reproduction` give the domain,
  source of the constraint, calculation, attempted counterexample and replay details.
- `bound` is a number in the same units. Use `claim` of `target_excluded` only when the
  bound strictly rules out the target. Use `optimum` only when a feasible result attains
  the bound. Neither measurement may contradict it.
- `author` and `reviewer` identify different participants. Record the independent
  check in `review`. The reviewer must return a `verdict` of `confirmed`.

The writer checks file contents and digest at submission. Totals summarize the stored
decision. They do not recheck external files. The coordinator must verify identities,
evidence and reasoning before submission. The writer checks consistency and cannot
authenticate a reviewer or establish that a physical assumption is true.
