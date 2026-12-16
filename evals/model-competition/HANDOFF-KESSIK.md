# Handoff: model competition evidence for Kessik Mac

December 16, 2026. For the session that builds the Mac routing comparison
(`kessik/Mac/ROUTING-HANDOFF.md`). This package is separate from that work and does
not duplicate its first comparison (reopening a long thread quickly). It gives the
Mac a second, broader source of evidence: nine frozen cases across nine kinds of
engineering work, independent hidden grading and dated Claude baselines recorded
before Claude access changes.

## What Kessik Mac can rely on

- `python3 -B evals/model-competition/mc.py report --json` prints every entrant's
  pass rate, mean quality, false completions, convincing failures, tokens per run,
  tokens per accepted result and modeled owner minutes, plus a per-case table. Each
  entrant is `engine/model@effort`. The task family is the case `category`.
- `mc.py run <case> --adapter <claude|codex> --model <id> --effort <level>` runs one
  isolated trial and appends one JSON line to the private ledger
  `~/.local/state/model-competition/ledger.jsonl`. Fields the Mac needs: `run_id`,
  `case`, `category`, `spec_digest`, `scoring_version`, `engine`,
  `model_requested`, `models_actual`, `effort`, `started_at`, `finished_at`,
  `wall_seconds`, `tokens` (input, cache_write, cache_read, output, total, or null
  when unknown), `cost_usd_equiv` (Claude only), `verdict`, `quality`, `flags`.
- `spec_digest` identifies a frozen case version. Compare two results only when the
  digest and `scoring_version` match. The digest is also the B6 `--pair` value.
- `mc.py export-b6 --ledger <path>` writes the first trial per case and entrant in
  B6 format; `mc.py b6-report` runs `scorecard.py`'s own pairing and decision rules
  on it. Nothing is written to the live B6 ledger unless a person runs the printed
  `scorecard.py record` commands (`export-b6 --print-commands`).
- `mc.py crosscheck <run_id>` reads the observer database read-only and returns
  Kessik's independent token count for that run's workspace next to the runner's
  count.

## What Kessik Mac must not do

- Read or display anything under `~/.local/state/model-competition/hidden-src`,
  `runs/*/grade.json` check details, or the key. Show verdicts, scores and flags
  only. A participant that can see check names can learn the hidden cases.
- Rank across different `spec_digest` or `scoring_version` values, or treat a
  missing token count as zero.
- Treat a baseline as a routing decision. The baseline is one trial per case per
  model. It nominates; repeated independent wins decide (BUILD-PLAN rule 3).
- Count `cost_usd_equiv` as subscription spend. It is the API list-price equivalent
  that Claude Code reports. Subscription windows come only from the provider's own
  reading.

## Integration steps, smallest first

1. Show the competition report beside the routing comparison: one row per entrant,
   quality first, then tokens, then time, with the date and case versions.
2. Add Neon. Install the Antigravity CLI on the mini, fill `adapters/neon.json` with
   its exec command under the same outer sandbox rules as `adapters/codex.json`, and
   run the nine cases. Until then, `mc.py prepare` plus `mc.py grade-dir` grades a
   hand-run entrant.
3. Run Astra (GPT-6.3 through Codex) at Medium and High on the same nine cases, to
   answer the BUILD-PLAN question about effort without changing provider.
4. Feed results into the recommendation filter by task family. Keep the current
   route when a family has fewer than two independent wins.
5. When a provider ships a new model, run the nine cases before any routing change.
   Add one new case per month from a real failure, built and sealed by a model
   other than the one being evaluated, so the set does not drift toward one
   author's habits.

## Open evidence the recorder should collect

The runner measures tokens, time and hidden-check results. It cannot measure owner
minutes, later defects or subscription percentage per trial. `cost-model.json`
holds the current assumptions for owner time; replace them with B6 measurements
when the Mac records review time for real accepted work.
