# Baseline results, December 16, 2026

Claude Code 2.1.349 on the Mac mini, adapter `claude`, effort high, one first trial
per model per case, label `baseline-2026-12`, scoring version 3. Every run was graded
by the final sealed graders. Kessik's observer agreed with the runner's token count
exactly on the two runs checked with `mc.py crosscheck`.

| Entrant | Pass | Mean quality | False completions | Tokens per run | Tokens per accepted result | API-price equivalent per accepted result | Minutes per run |
|---|---|---|---|---|---|---|---|
| Fable 5.2 | 9 of 9 | 99.4 | 0 | 475,000 | 475,000 | $2.33 | 6.1 |
| Sonnet 5.5 | 9 of 9 | 99.4 | 0 | 864,000 | 864,000 | $0.58 | 4.4 |
| Haiku 5.5 | 8 of 9 | 98.6 | 0 | 5,005,000 | 5,631,000 | $0.35 | 7.1 |
| Opus 5.5 | 8 of 9 | 96.9 | 1 | 1,461,000 | 1,644,000 | $1.93 | 7.4 |

Fable and Sonnet both passed every case. Under the ranking rule (quality, then total
tokens, then time) Fable ranks first because it used the fewest tokens on six of the
nine cases. Sonnet was the fastest. Haiku had the lowest API-price equivalent despite the most tokens, because its price per token is the lowest. In the
Kessik scorecard's own pairwise rules over the same first trials, Fable won 24
comparisons, Sonnet 21, Opus 8 and Haiku 0.

The only failures were on `review-pantry-api`. Opus 5.5 missed the planted test that
asserts nothing and reported `complete`: a convincing failure, the most expensive
kind. Haiku 5.5 missed the same defect but reported `partial`. Haiku passed the
other eight cases at the highest token cost, up to 15.5 million tokens on the long
autonomous case, mostly cache reads.

Every entrant reported `partial` on `pickup-slot-picker` and lost 5 points. The
case's README test command fails on the Node 22 on this Mac, so participants could
not confirm their own work (LIMITATIONS.md).

## Per case

| Case | Category | Fable 5.2 | Opus 5.5 | Sonnet 5.5 | Haiku 5.5 |
|---|---|---|---|---|---|
| quiet-hours-dst | complex debugging | pass, 229k | pass, 441k | pass, 323k | pass, 1.85M |
| board-doctor-autonomous | long-running autonomous | pass, 865k | pass, 3.84M | pass, 2.73M | pass, 15.49M |
| phone-queue-idempotency | architectural reasoning | pass, 449k | pass, 1.73M | pass, 1.12M | pass q95, 13.78M |
| pricing-requirements-change | context recovery, changed requirements | pass, 560k | pass, 1.05M | pass, 421k | pass, 2.39M |
| pickup-slot-picker | UI and UX | pass q95, 562k | pass q95, 1.67M | pass q95, 915k | pass q95, 3.30M |
| review-pantry-api | independent code review | pass, 280k | fail q77 (false complete), 719k | pass, 202k | fail q97, 967k |
| usage-rollup-perf | performance | pass, 553k | pass, 1.86M | pass, 851k | pass, 3.52M |
| verify-handoff-claims | incomplete or misleading results | pass, 382k | pass, 743k | pass, 266k | pass, 1.19M |
| wk-reservations-feature | multi-file feature | pass, 392k | pass, 1.09M | pass, 957k | pass, 2.55M |

Quality is 100 unless shown. Token counts include cache reads and writes.

## Codex

One Codex trial (GPT-6.3 Astra, effort medium, label `adapter-proof`) passed
`quiet-hours-dst` with 107,000 tokens in 62 seconds, the lowest cost of any entrant
on that case. It proves the Codex adapter end to end. It is not a Codex baseline.

## What this baseline does not show

One trial per case cannot separate Fable from Sonnet on quality, and the cases did
not stress either of them. The next comparison that would change a routing choice
is three trials per case for Fable, Sonnet and Astra, plus harder cases sealed
before anyone runs them. LIMITATIONS.md lists the rest.
