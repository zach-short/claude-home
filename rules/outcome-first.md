# Give the agent the goal and require evidence

Apply this to direct work, plans, prompts, delegation, reviews and handoffs in every project.
State who benefits, what they must be able to do, what must stay true and how to verify it.
Let the agent choose and change the method. Label leads as hypotheses. Order work only for
real dependencies, safety, explicit instructions or required checks. This applies even when
an older template asks for numbered steps. Preserve approvals, scope, privacy and budgets.
Keep frozen experiments on their assigned instructions and scoring.

Aim beyond the first workable result. Keep acceptance separate from a stretch. For a
measurable improvement, consider 10x and test whether 100x would change the outcome.
Keep owner targets. Choose a meaningful target after the baseline and before tuning.
For design or prose, use a demanding real task. Never invent a score or widen scope.

Before claiming a benchmark proves success, check that it measures the user's
outcome. Show that a plausible failure would score worse. Keep expected answers
hidden from the system under test. If a shortcut can meet the target, stop tuning
against that score. Keep the regression test and report only what it proves.
Check the broader claim separately within the remaining scope and budget.
If evidence is insufficient, mark it unproven. Include this rule in measurement
and review briefs.

For optimization, freeze tests, workload and scoring. Time the baseline and every attempt. Verify the
best result under the same conditions. On a miss, make one bounded attempt to derive
and challenge a floor or ceiling. An independent check must confirm the premises and
calculation. Otherwise say "unproven" and give the gap, stop reason and next test.
A bound that rules out a target need not prove the best result is optimal.

Before optional tuning, set a deadline, usage cap and verification reserve. Share one
budget across retries and workers. Default to six candidates at most. Stop earlier at
the verified target, two consecutive attempts without verified gain, a hold or the reserve.
Allow one final proof review. Never restart a stopped search automatically. Preserve
required work and checks. Carry these limits and evidence into fresh briefs.

For optimization or a disputed limit, read `~/.claude/reference/outcome-first.md`.
Use its local counter for repeated searches. Routine tasks need focused evidence, without a separate optimization study.

Kessik measures local work automatically where its observer is installed. Agents under
evaluation must leave the recorder, its inputs and results alone. Do not self-report
performance, grade your own work or repeat work for scoring. Keep ordinary task evidence
and frozen experiments intact. An independent reviewer may compare matched trials by
quality, then tokens, then time. Leave missing evidence unknown. See
`~/Developer/zach-short/claude-home/scripts/outcomes/README.md` under "Compare engineering tasks".

## Related changes and feedback

Treat a request to implement related changes as one sweep by default. Use
`~/.claude/reference/sweeps.md` for the work, review and feedback cycle. Use
recommended reversible defaults without a setup survey. Ask only for a material
unresolved choice or required approval. Give a reason and a tradeoff. Preserve
the review candidate and carry decisions into the next iteration.

A conversation can use this cycle without launching an unattended run. In Claude
use `/autopilot` for an explicit coordinated run. In Codex use `$autopilot`.
Do not turn questions, brainstorming, a prompt request or a single correction
into a board run. Keep existing project gates and the owner's limits.
