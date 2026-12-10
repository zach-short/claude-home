# passoff suite: baseline and findings

## Baseline, 2026-12-09

Claude Code 2.1.339. Runs on Opus 5.5, judge Sonnet 5.5, three runs per arm. Cost about 2.80
dollars and 2.5 minutes for the four cases.

| Case | With the skill | Without the skill |
|---|---|---|
| `light-tier-string` (a stated one-line string change must get the Light tier) | header 3/3 | header 0/3 |
| `deep-tier-money` (a refund calculation bug must get the Deep tier) | header 0/3, standalone 3/3 | header 0/3, standalone 2/3 |
| `owner-call-marker` (an owner decision must carry "owner's call" and be held) | marker 3/3, held 3/3 | marker 0/3, held 2/3 |
| `not-in-scope` (rejected options and house rules must be in the prompt) | negative list 3/3, rules inline 3/3 | negative list 2/3, rules inline 3/3 |

Overall score 0.875 with the skill. Mean difference against no skill: 0.5.

## Findings about the skill

1. **It under-tiers money paths.** In six of six runs on `deep-tier-money` it chose Default
   (Opus) for a refund calculation bug that passes today's tests. `rules/model-routing.md` puts
   money paths in Deep. The skill's tier step asks its four questions from the lowest tier up
   and takes the first yes, so a clear change on a money path stops at Mechanical or Default
   before the Deep question is asked. One earlier run did choose Deep, so the result varies.
2. **It can build ahead of an owner's call.** In three of eight runs on `owner-call-marker` it
   marked the opt-out question as the owner's call but still told the builder to wire the
   email live before the answer (steps 1 to 5), so the default would ship. The judge failed it
   in all three votes. The baseline's three runs all passed, so the rate is uncertain.

Both were fixed on 2026-12-09; see the next section.

## After the fix, 2026-12-09

The skill's tier step now asks the silent-failure question first (money paths, sync and merge
rules, a message that must never send are Deep however clear the change), and part 6 says a
step that an owner's call decides comes after the call, with no default shipping before it. The
stamp is marked `adapted`, so a personal-config re-run keeps the edit. Same settings as the
baseline (Opus, judge Sonnet, three runs per arm); cost 2.92 dollars.

| Case | Before (with the skill) | After (with the skill) |
|---|---|---|
| `deep-tier-money` | header 0/3, standalone 3/3 | header 3/3, standalone 3/3 |
| `light-tier-string` | header 3/3 | header 3/3 |
| `owner-call-marker` | marker 3/3, held 3/3 (3 of 8 failed over all runs) | marker 3/3, held 3/3, and 5/5 in five more runs |
| `not-in-scope` | 3/3, 3/3 | 3/3, 3/3 |

Overall score 0.875 before, 1.0 after. Mean difference against no skill: 0.58.

A fifth case, `mechanical-not-deep` (a byte-identical helper moved into `packages/core`, seven
callers, every gate catches a mistake), guards against the fix pushing ordinary rows to Deep.
All three runs chose Light (Haiku), never Deep: the guard passes. Without the skill no run wrote
a header at all.

## Finding 3, fixed 2026-12-10

**A stated multi-file move got Light, where the routing table says Mechanical.** In
`mechanical-not-deep` the skill chose Light (Haiku) in three of three runs, because its Light
question ("does the prompt state the change and the place") is a yes for any well-written
prompt. Zach chose Mechanical for such a change (2026-12-10). The Light question now needs one
place (a string given in full, one value, a one-file rename) where a grep or a picture shows a
wrong result at once; a clear change that spans several files is Mechanical even when the
prompt names every file. The guard's grader now requires Mechanical or Sonnet.

Full suite after this change, same settings, cost 3.76 dollars: all five cases 3/3 with the
skill (overall 1.0); `light-tier-string` still gets Light. Mean difference against no skill:
0.73.
