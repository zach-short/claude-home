# Independent review of the floor claims

Written by a separate reviewer agent that read only the aggregate ledger and the code. The replay defects it found (compaction clamp, missing extra requests, cache lever after compaction) were fixed afterwards; see README.md.

Arithmetic redone from `parts` in ledger-30d.json. Code read, not run. Nothing under ~/.claude or ~/.codex was read.

## 1. Raw tokens overstate cost: holds with correction

Reproduced: Claude cache reads 96.95%, weighted/raw 0.1054, multiplier 32.8. Codex 97.68%, 0.1362, 43.1. A reported run total converts at about 0.105 (Claude) or 0.136 (Codex).

Challenges:
- The ratio is a 30-day aggregate. A 33-worker run has more first-request writes than average, so its ratio is probably higher.
- Weights are an API proxy. With 1-hour writes (2x) Claude is 0.1245; with read 0.1 it is 0.1538. The ledger cannot tell 5-minute from 1-hour writes.
- Dedup is per file. Resumed or forked sessions copy old assistant lines with usage into a new file, so some requests may count twice.
- Unverified: the Codex event name `token_usage_record` and whether its output includes reasoning. Claude output is 866 tokens per request; if transcripts undercount output, the output share is higher.

Corrected: at API ratios, observed tokens are about 7x to 10x weighted cost; a run's own mix must be measured before converting its total.

## 2. Context-only ceiling 76% / 87%: holds with correction

Derivation is correct: with output fixed and context at zero, saving <= 1 - output share = 76.3% (Claude), 87.1% (Codex).

Escapes:
- **Fewer requests: not an escape.** Request count is not in the bound. Batching cannot pass 76% unless output also falls. The claim lists it as a route; that is wrong.
- **Less output: real.** Smaller context can cut thinking; better handoffs cut repeated work. Needs matched trials; the replay holds output fixed.
- **Cheaper model: real** (price level, not share).
- **Allowance weights: the largest unknown.** Raw counting gives a 99.5% ceiling; read 0.1 gives 83.8%; 1-hour writes give 79.9%. The user's goal is allowance, so 76% is proven only under API weights.
- **The bound is loose.** If first-request context were irreducible, the ceiling is 47.8% (Claude), 72.3% (Codex).

Corrected: under API weights, any lever with fixed output saves at most 76% / 87%, whatever the request count. 90-99% needs less output, cheaper models, or an allowance that weights cache reads more than the API does (unmeasured).

## 3. Decomposition 37 / 21 / 19 / 23: holds with correction

Reproduced rest = 22.4%. Implied exposure: 42 later requests per output token, 47 per tool token. These are consistent.

- Denominator is all context (input + write + read), not only reads. The label is loose; units match.
- Off-by-one is consistent: both kinds first enter as writes inside the denominator.
- Units: tool output is chars/4 against real tokens. Code and logs run nearer 3 to 3.5 chars per token, so 19% is probably low.
- Overcount risks: if later requests strip earlier thinking, 21% is high. Claude Code can clear or truncate old tool results without a compact_boundary, so 19% can be high. Resumed sessions hold old tool results dated before the first request; these count in exposure and also inside the "fixed prefix" (double count).
- "Fixed prefix" is first-request context, including the brief and resumed history. It is not all removable overhead.

Corrected: about one third first-request context (not all fixed), about one fifth re-read model output (upper estimate), about one fifth re-read tool output (estimate, error direction uncertain), rest unattributed.

## 4. Replay credibility: fails as stated

"none" = 0.0% proves only identical bookkeeping (uncached input is priced at 1.25, a 0.003% error). It tests no counterfactual.

Defects that credit false savings:
1. **Compaction clamp, still in the revised file.** `offset` and `floor` do not reset at a real compaction. After a compaction `r.context - offset` can be negative, `ctx` clamps to 0, and those requests pay nothing until context regrows past the offset. This inflates every reset figure, most for Codex (52 compactions; top 5% of sessions carry 80% of cost). Fix: at each compaction set offset = 0 and floor = the post-compaction context.
2. **Prefix lever** cuts everything above 20K, the brief included, with no rediscovery charge.
3. **Rediscovery and digest misses add no requests,** though each needs tool calls that carry the full context. The 30K, 5% miss and 17% ratio are assumed. An unnoticed missed fact is a quality cost the replay cannot see.
4. **Cache lever** prices the post-compaction rewrite as a read (a context drop gives own_new = 0), so it is not a clean bound of avoidable rebuilds.
5. Digest keeps the original write at first ingestion (conservative, small). Digesting Read output can break edits that need exact text.

Old reset bug: resets fired every 68K of growth, not 100K; with rediscovery over 100K they fired every request and overhead made results worse. At the defaults the net direction cannot be found without a rerun, so the old 22.4% / 43.1% may be wrong in either direction. Defect 1 still biases upward.

Corrected: the replay can rank levers only after the compaction fix, and then only as "modelled, output fixed, unvalidated". Reset and combined figures are unproven until the fixed replay runs and matched live trials measure rediscovery cost.
