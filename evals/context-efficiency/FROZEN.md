# Frozen workloads and criteria

Frozen on 2026-12-16 at 21:45 UTC, before any candidate was written. Do not edit the cases, keys
or scorers below after this point. A new check goes in a new file with its own baseline.

## W1: command output that an agent reads

- Cases: `workloads/w1_tool_outputs/cases/`, 12 real outputs from python3, go, node, swiftc,
  grep and git on disposable projects (`make_cases.sh`). Digest of cases, keys and generator:
  `e3f83808dae8aaca`.
- Keys: `workloads/w1_tool_outputs/keys.json`, 75 facts that the next action needs. The
  candidate code never reads this file.
- Held out: 10 more cases with keys, built by a separate agent that cannot read this folder.
  They are scored once, after tuning stops, and never used for tuning.
- Scorer: `bench/score_w1.py` (digest `0bef994f816c67de`). Kept when the exact fact text is in the view
  after whitespace is collapsed. Tokens are characters divided by 4 for every method.
- Controls that must score worse than the raw output: head and tail 40 lines, tail 80 lines,
  head and tail 10 lines. Measured before tuning: recall 0.533, 0.507 and 0.320 against 1.000.

Acceptance for a digest (quality first):
1. Recall 1.000 on the 12 tuning cases.
2. Recall at least 0.95 on the held-out cases, and every case with a nonzero exit keeps at
   least one error message fact.
3. The full output stays on disk and the view names its path, so a miss costs one more read.
4. Then cost: tokens on outputs above 2,000 tokens at most 25% of raw. Stretch: 10%.

## W2: handoff between phases and workers

- Scenarios: `workloads/w2_handoff/`, built by `make_scenarios.py` with fixed seeds.
- Keys: the live requirements, decisions, ruled-out approaches, open failures and evidence of
  each scenario, and the stale values that a correction replaced.
- Scorer: `bench/score_w2.py`. Live recall, stale values shown as current, and tokens.
- Controls: last 20 messages, and first message plus last 10 messages.

Acceptance for a capsule: live recall 1.000, zero stale values shown as current, and size at
most 10% of the transcript it replaces.

## Lifecycle cost model

`tools/replay.py` replays the measured request sequence of real sessions with counterfactual
context sizes. It holds model output fixed, so it never credits a saving from doing less work.
Prices are API price ratios (`tools/usage_ledger.py`); subscription weights are not public.

## Search limits

One ledger in `private/search.db`: 4 hours, 50 minute verification reserve, 6 candidates.
Stop after two candidates in a row without a verified gain.

## Addendum (2026-12-16, no criteria changed)

- W2 was described above at freeze time, but its scenarios and scorer were written after this
  file and committed together with the ledger tool (commit ecdd46d). The scenarios were written
  before the capsule code and were not changed after it was scored.
- W1 held-out set 1 was scored once against candidate 1, then used to diagnose candidate 2, so
  it is a development set after that point. Held-out set 2 was built afterwards by another
  separate agent and scored once against candidate 2.
- The replay had two defects found during the work (reset loop, free requests after a real
  compaction). Both were fixed with tests that fail on the old code; only fixed numbers are used.
