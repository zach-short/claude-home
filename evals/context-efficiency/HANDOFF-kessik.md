# Integration handoff for the Kessik Mac agent

This branch (`worktree-context-efficiency` in claude-home) adds measurement code and two working
tools under `evals/context-efficiency/`. Nothing here changes Kessik, the recorder, any skill or
any provider setting. The findings are in `README.md`; this note covers what Kessik can take.

## 1. Record the token parts, not one total

Kessik stores one `tokens` number per response. For Claude it is the sum of input, cache
write, cache read and output; for Codex it is `total_tokens`, which includes cached input. In
the last 30 days 97% of that sum was cache reads, which cost 0.05 of an input token on Opus 5.5.
So the stored total ranks runs by how often they re-read context, and it is about ten times the
price-weighted cost.

Proposed change, for the Kessik owner to decide:

- Add four columns to `usage`: `input`, `cache_write`, `cache_read`, `output`. The observer
  already reads all four fields (`observe.py` lines near 221 for Claude, and
  `token_usage_record.usage` for Codex, which has `cached_input_tokens` and
  `cache_write_input_tokens`). Keep `tokens` for compatibility.
- Add a `weighted` view with a price profile table, so reports can show both the raw count and
  an input-equivalent cost. The ratios and their sources are in `tools/usage_ledger.py`
  (`PROFILES`). Subscription weights are not published; label weighted figures as API-price
  proxies.
- Record per response the context size (`input + cache_write + cache_read`). Two derived
  numbers explain most of the cost of a run: requests times mean context, and the first-request
  context of each worker.

## 2. Metrics worth a column on the run report

Each of these is computed by `tools/usage_ledger.py report` from local logs today and could be
computed from the columns above:

| Metric | Last 30 days, Claude | Codex | Why it matters |
|---|---|---|---|
| Weighted cost / raw tokens | 0.105 | 0.136 | Converts the headline number into cost |
| Re-read multiplier (observed / new tokens) | 32.8 | 43.1 | How many times each new token is re-read |
| Worker first-request context, median | 61K | n/a | Fixed cost paid on every worker request |
| Share of context that is the fixed prefix | 37% | 17% | Size of the prefix lever |
| Cache rebuild share of writes | 31% | 11% | Writes paid twice after a cache expiry or prefix change |
| Tool output share of context reads | 19% | 51% | Size of the output-digest lever |
| Late / early context per session | 1.47 | 1.69 | Growth across implement, verify, repair |

A run report that shows these for one request family (lead plus workers) answers "why did this
run use 367M tokens" without reading any chat text.

## 3. Tools that can run beside an agent

- `tools/task_ledger.py`: an append-only JSONL of goal, requirements, decisions, ruled-out
  approaches, evidence and open problems, with `capsule` (current state, replaced values
  removed) and `check` (does a free-form handoff omit a live requirement). Kessik could show
  the capsule size and the `check` result at each handoff, and count handoffs that failed the
  check as a quality event linked to the outcome ID.
- `tools/ctx_digest.py`: wraps a command, keeps the full output in a log file and prints a
  digest. It is not ready as a default: on the second held-out set it kept 76% of the needed
  facts (see `README.md`). Use it only for outputs above a size threshold and only where the
  agent is told the full log path, or keep it as an experiment.
- `tools/replay.py`: replays recorded request sequences with counterfactual context sizes.
  Kessik can use the same method to estimate a lever's effect from its own data before a live
  trial.

## 4. What the independent evaluation should test live

The offline evidence covers information retention and cost arithmetic. It does not show that
agents keep the ledger up to date, act correctly on a capsule, or read the full log after a
digest miss. A matched live comparison should measure, per outcome ID: first-pass acceptance,
owner corrections, missed requirements found later, and weighted cost, for these arms:

1. Current workflow.
2. Workers launched with a lean prefix (restricted tools and instructions) and a capsule brief.
3. Arm 2 plus a phase reset with the capsule at about 100K tokens of growth.

Rank quality first, then weighted cost, then time, as `~/.claude/reference/sweeps.md` says.

## 5. Privacy

`usage_ledger.py` reads only numeric usage fields, tool names, timestamps and the length of
tool results. File paths of Read calls are reduced to salted digests that change every run.
The aggregate files it writes stay in the ignored `private/` folder.
