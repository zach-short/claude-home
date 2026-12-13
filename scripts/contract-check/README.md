# Check a row contract before the build

Run these commands with Python 3.9 or later in this directory. Each command prints one
JSON report. Exit 0 accepts the input. Exit 1 refuses it. Exit 2 indicates a usage error.

```sh
python3 -B contract_check.py form item.md
python3 -B contract_check.py red item.md results.json --base "$base_revision"
```

## Write the contract

Use one level-two Contract heading. Put one field on each line. Each state and check
has a unique ID. Each check names its state and says whether the behavior is new or
present. Use two spaces to indent continuation lines within a list.

```markdown
## Contract
Surface: logic
Decisions that apply: none

### States to reach
- S4. Open the test list.

### Checks that run
- C8 (new, S4). The first row shows the date.
- C9 (present, S4). The row count equals the number of source records.
```

Separate surface names with commas. The rules for each surface apply together.

| Surface | Extra fields |
| --- | --- |
| logic, sensitive | Review approvals remain separate. |
| screen, motion | Add `Prototype state: NAME, approved YYYY-MM-DD` or `Prototype state: no visible change intended`. Include a `### Look list` bullet that names the standing look list. |
| job-state or live job state | Describe the recording procedure under `### Live job script` with at least one bullet. |
| owner-step or owner step | Under `### Owner step`, give separate bullets for `Command:`, `Directory:`, `Machine:` and `Dry run:`. Record the result or `no test account`. |

An omitted Mode means Standard. For `Mode: Optimize`, add a section like this one.
Use the same units for all values. The checker reads the last number of each result
as its value. End a baseline that lists samples with the comparison statistic.

```markdown
### Measurement protocol
- Metric: elapsed time
- Units: milliseconds
- Direction: lower
- Minimum acceptable result: 45
- Stretch target: 25
- Baseline: median 55
- Protected checks: C9
- Workload: frozen test list A
- Environment: host A, one worker
- Timing boundaries: start at open and stop after the last row appears
- Warm-up: two runs
- Repetitions: 5
- Comparison statistic: median
- Budget: 20 minutes and two attempts, including five minutes for verification
```

Use lower or higher for direction. The checker also accepts combined fields such as
`Metric: elapsed time in milliseconds. Lower is better.`, `Warm-up: two runs. Measure five repetitions. Compare medians.`
and `Minimum acceptable result: 45 ms. Stretch target: 25 ms.`.

For `Mode: Research`, omit direction and targets. Add a `Question:` bullet and a
`Deliverable: measurements and reproduction steps, competing explanations and limits of the evidence. No product merge.`
bullet. The baseline can name the revision to measure first.

## Record the red run

Keep the item, base revision, report and raw probe output in private run storage.
Before edits, a trusted project runner must verify the checkout, enter every state
and run every check. Use the item SHA-256 from the form report. Supply the expected
base revision independently on the command line. For the example above, the runner
writes a results file with this structure.

```json
{
  "base": "revision-id",
  "item_sha256": "replace with the digest from the form report",
  "states": {"S4": "reached"},
  "checks": {"C8": "assertion-failed", "C9": "pass"}
}
```

Record `assertion-failed` only when the named assertion observed the expected missing
behavior. Record `error` for setup failures, timeouts, unrelated failures or unknown
causes. An exit code alone cannot establish the cause. Every new check must have
`assertion-failed`. Every present check must have `pass`. A present-only row is valid.
The checker requires exactly the declared IDs and rejects duplicate JSON fields.

The report gives the reason, evidence paths and the first failing ID when available.
The script checks form and recorded outcomes. It never executes item text. It cannot
authenticate a runner, verify an approval or judge the accuracy of free text.

## Test the checker

Run `python3 -B test_contract.py` for local tests. Run `python3 -B acceptance.py` with
the adjacent opportunity-research checkout for the 16 form cases and five captured
baselines in `docs/kessik-platform/eval-set/contracts`. The test runs the synthetic
probe with fixed arguments in a temporary directory for each capture. Only the test
reads the expected verdicts.
