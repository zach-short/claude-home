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

Neither is fixed yet. A fix to the skill's text is tested by running this suite before and after.
