# How to set a hard goal and verify the result

Use the parts that affect the decision. A typo needs a correction and a read of the
sentence. A performance claim needs a comparison another person can reproduce.

## Write the brief

> Help [person] do [task] under [difficult real condition]. Success requires [observable
> result and checks]. Aim for [ambitious outcome] within [time, attempts and usage].
> Preserve [behavior, evidence, scope and owner decisions]. Choose your approach.
> Show [proof]. If blocked, record what you verified and what would settle the open point.

Keep any method the owner explicitly required. Separate constraints from ideas. A prior
implementation, an untested diagnosis or a proposed library is a lead. Ask whether a
different solution could satisfy every check. If it could, leave that choice open.
Carry forward the remaining budget, existing evidence and unresolved decisions on retry.

For a screen, describe a person using it with realistic content, an interruption and a
recovery. Check that interaction on the intended platform. Preserve approved designs and
record the owner's preference separately from task success. For research, find evidence
that could reverse the conclusion. For prose, check what the intended reader can decide
or do and whether the source supports it.

## Check what a score proves

Name the claim and the user outcome it represents. Before tuning, identify a
failure the benchmark should detect. Before claiming success, show that it does.
Use existing evidence when it answers that question. Otherwise use a separate
control, such as a known failure or an input missing the information needed to
succeed. Keep expected answers in the scorer. For a claim about unfamiliar work,
reserve representative cases the system has not seen during tuning.

For example, a routing test gave the lead the correct category. All five cases
still passed when meaningless text replaced every question. The test verified
dispatch given a category. To measure judgment, let the lead see only the request
and permitted context, then compare its choice with an independent assessment.

A perfect score can justify stopping on the first attempt if it supports the
claim. If a control exposes a shortcut, stop tuning against that score. Preserve
the original result and any narrower success. Record the gap. Check a separate,
more representative comparison only within the remaining scope and budget.
Give it its own baseline. Never change a frozen evaluation, reset the counter
or restart a stopped search. If evidence is insufficient, report the broader
claim as unproven and name the next test.

## Measure an improvement

- Keep the owner's target. Otherwise measure first. Consider reducing the limiting cost
  tenfold or a rare failure a hundredfold. Pick the ambitious result that matters most.
  Explain the choice. Use an absolute target when a ratio has a zero baseline, hides
  a small sample or exceeds a known maximum. Keep required checks separate.
- Fix the starting revision, metric, units, inputs, environment, timing boundary, warm-up,
  repeats and statistic. Keep tests, expected results, coverage and scoring unchanged.
  Add new checks separately. If the comparison is flawed, disclose it and establish a
  new baseline before comparing. Retain the old record.
- Time the baseline and each attempt. Keep raw results, failures and variation. Check the
  whole task for displaced work or lost quality. Recheck the best candidate against the
  original under the same conditions. Report a gain within the noise as inconclusive.
- If the first approach stalls, measure the remaining cost. Try a materially different
  approach when time permits. Protect the verification budget. Keep the best verified
  version, including the original if necessary. A relay cannot reset the budget.

## Stop the search

Apply these limits to extra optimization, including a study of a limit. Keep the
original deadline, attempt budget, usage limit and verification reserve if stricter.
If unspecified, choose a finite time box and usage allowance within existing authority
before starting. Keep time for the final replay, proof and required checks. Unknown
capacity cannot authorize extra calls. Do the required work even if a stretch is missed.

Use one private ledger for the objective across engines, metrics, retries and handoffs.
The coordinator reserves each candidate before work starts. A distinct proposed change
or experiment counts once. The repetitions fixed for its measurement count together.
An interruption still costs an attempt. Do not split a search to gain more attempts.
Keep a short record of each hypothesis, timing, result and evidence path.

On this Mac use `~/Developer/zach-short/claude-home/scripts/run-limits/search_budget.py`.
Read the [counter instructions](../scripts/run-limits/README.md#optional-search) for commands.
Where unavailable, record the same limits in the shared task record. Use one coordinator.
If the record cannot be recovered, stop optional trials. Never infer unused budget.

Stop on the first applicable condition. The evidence confirms the stretch goal, the next
trial cannot fit, the usage cap or reserve starts, the work is held, or the trial cap is reached.
Default to six candidates total. After one attempt without a verified gain, change the
hypothesis. After two in succession stop tuning. A noisy result, failure or interrupted
candidate counts as no gain. These are search limits, never evidence of impossibility.
For a blocked dependency, continue unrelated approved work.

## Test a claim of a limit

On any missed target, use the reserve for one proof pass, including one independent
review. If time or evidence is missing, mark the claim unproven immediately. A rejected
proof ends the pass. No automatic retry, new worker or reset. A later investigation
needs new evidence or changed constraints and a fresh authorized budget.

1. State what must hold for every allowed solution. Cite the source, metric, units,
   workload and scope. Derive the inequality. Account for overlap, measurement error
   and uncertainty. A model of one machine cannot establish a limit on another.
2. Try to break the argument with a different valid method. Supply reproducible inputs,
   result and counterexample search. Have a separate authorized checker reproduce the
   calculation and challenge each premise. If unavailable, mark the claim unproven.
3. For smaller-is-better, a proven lower bound strictly above the target excludes it.
   For larger-is-better, an upper bound strictly below the target excludes it. Equality
   leaves the target possible. An exact optimum needs a valid result attaining the bound.
   An uncertainty interval only supports a claim as strong as its conservative endpoint.

A mandatory 40 ms wait inside every valid run rules out 30 ms. A measured 65 ms run
still leaves 25 ms unexplained. For throughput, a hard capacity of 600 units per second
and a mandatory 3 units per item allow at most 200 items per second. A verified 180
does not prove 180 is the ceiling. Either proof fails if a valid method escapes its premise.

Report the required checks, best verified result, target and gap, bound and its scope
or "unproven", stop reason and next test. Keep raw evidence private. Use the
[reviewed proof format](../scripts/outcomes/README.md#reviewed-bounds) for Kessik B6.
Missing a stretch alone cannot block acceptance. Missing required evidence still can.
