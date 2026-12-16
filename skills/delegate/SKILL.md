---
name: delegate
effort: medium
description: Deliver a scoped board row in isolation. Verify the result and select independent review by the consequences of a failure. Use for delegated work and Autopilot workers.
---

<!-- personal-config v0.9.0 · 2026-11-06 · config c88989b6 · standard v2.2.0 · adapted -->

# /delegate

Use `~/.claude/reference/sweeps.md` for first-pass quality, review and feedback.
A row delivers one observable outcome inside the current sweep. A builder owns
its result. The coordinator owns the board, risk decision and combined check.
Keep explicit project gates, review requirements and holds.

## The tiers

| Tier | Model |
|---|---|
| Deep | Fable 5.2 |
| Default | Opus 5.5 |
| Mechanical | Sonnet 5.5 |
| Light | Haiku 5.5 |

Pass the Agent tool's `model` parameter the family each name belongs to, as that parameter lists
its values. Where a name maps to no family the tool lists, or a tier is `<unset>`, ask the owner
before step 2, or, under `/autopilot`, hold the row. Never guess.

## Agent effort

Use this table for every new Agent call here and under `/autopilot`. Set `model` and
`effort` on each call, including parallel calls. Use named or other non-fork agents.
A sentence in a brief cannot set effort. Keep the assigned tier, review rules and caps.

| Assignment | Agent effort |
|---|---|
| Light builder or scout doing a simple factual lookup | `low` |
| Mechanical or Default builder, integration, scope or Default decision | `medium` |
| Standard auditor, audit sweep, triage or verification | `medium` |
| Deep builder, Deep decision or Deep review | `high` |

An explicit owner or approved experiment assignment takes precedence. Otherwise use
the role above, with Deep taking priority. Reserve low for simple work with an immediate
check. Use medium when a lookup or check requires judgment. Use high for a difficult
diagnosis or conflicting evidence that the assigned worker must resolve. Record the
reason. A retry, long run or large diff alone never raises effort. Never select
`xhigh` or `max` automatically.

A fresh relay keeps its assignment. Choose a fresh reviewer's effort independently.
A resumed agent keeps its launch effort, including during fixes and landing. Do not
restart it to change effort or reset a budget. Record requested effort beside the model
and flag any known override or unavailable control. If a required setting cannot be
honored, hold only that assignment. Never claim an unobserved effective level.

## 0. Preconditions

- Read the item, original goal, relevant decisions and exclusions. Respect board
  dependencies and live claims. A missing prerequisite holds the row. Planning
  cannot clear a missing commit. Use `/scope` only for unsettled scope or when
  required. Preserve any explicit owner gate. Apply approved project choices
  and recommended reversible defaults. Ask once for material unknowns. Under
  Autopilot return those to the coordinator and continue independent work.
- Record the worst credible consequence, required independent checks and any
  review-before-landing boundary. Record the actual request and owner decisions
  once in the sweep record. Keep required times, evidence and experiment fields.
  Use observed data only. Never ask the builder to score itself.

- **A Deep item is held** unless the person typed `/delegate` on that item in this session, or lifted it in
  the current `/autopilot` run by explicitly naming that row. A later explicit
  lift applies only to the named work after a fresh dependency and budget check.
  That is the authorization: say so in one line, and record it in the sign-off. A `/delegate` you
  loaded on your own lifts nothing. A named Deep item gets a Deep builder, and then an
  independent Deep review in step 3.
- **Never spawn a model above the repo's tier ceiling**, where its router has a "Tier ceiling"
  section.
- **Run in the primary checkout**, where the ledger and the board are written. If `git rev-parse
  --show-toplevel` is not the first path `git worktree list` prints, this is a worktree session:
  stop and say so.

## 1. Read and claim

Read the item fresh: never trust a status read earlier in this conversation.
Check its "Files it owns" against every other item marked `IN FLIGHT`. Two items that name the same file never run at
once, whatever their lanes say.
Claim it with `personal-config passoff claim <n>` before spawning anything, so a parallel
session sees the claim. Then find whether the item's file is tracked: it is when
`git ls-files --error-unmatch passoff/<n>-<slug>.md` succeeds here. Only a tracked file is
in a builder's worktree. Say which it is in the builder's brief.
Where it is tracked, commit the claim before step 2, naming the file:
`git commit passoff/<n>-<slug>.md -m "claim item <n>"`. The land step fast-forwards the
primary checkout, and git refuses a fast-forward that would overwrite an uncommitted edit to
that file.

## 2. Build, in a subagent

Spawn the `builder` agent (`subagent_type: "builder"`) with the assigned `model`, `effort` and
`isolation: "worktree"`. The `model` you pass overrides the profile's default. A worktree holds
only the files git tracks, and an agent in one cannot run git on another worktree. So before you
write the brief:

- Find each document the brief sends the builder to read, such as the working standard and the
  documents the item cites, that git does not track here. Give its absolute path in this
  checkout, to be read and never written, or carry the lines the builder needs in the brief.
- Pick the patch path: an absolute path outside the repo, such as a file in this session's
  scratch or temp directory. Keep the patch available for step 3.
- Write the base branch's name and the patch path where the rules below say `<base>` and
  `<patch>`.
- Pick the branch name, `row-<N>-build`, and write it where the rules below say `<name>`.
  Worktree isolation names every subagent branch `worktree-agent-<random id>`, and a list of
  those says nothing about what each one holds. The worktree's folder keeps its `agent-` name,
  so a cleanup that finds worktrees by their folder name still finds it. From here on, a
  subagent's branch is the name its report gives, never the one the Agent tool returned.

Give the worker a brief it can act on without a second planning pass.
Carry fixed owner instructions, exclusions, established facts and necessary
evidence inline. Link long supporting records. Preserve exact frozen prompts.
Do not append the entire board or repeat this skill in each brief.

- Outcome. What the person must accomplish in the hardest realistic case.
- Ambition. What exceptional success would change, separate from acceptance.
- Boundaries. Files, prior decisions, permissions, dependencies and exclusions.
- Acceptance. Observable behavior, preserved behavior, required gates and
  evidence for the most convincing failure. Leave the method open.
- Budget. Remaining time, turn limits, usage, verification reserve and any
  shared search counter. Include optimization rules only when applicable.

The worker should resolve material weaknesses before reporting. Give it the
following operational constraints once, including actual paths and commands.

- Before anything else, from your worktree's own directory, run
  `git branch -m <name>` as one plain command. If git refuses because the name exists, add
  `-2`, then `-3`, until it takes. Report the name that took; it is your branch everywhere below.
- Do not edit the ledger (`HANDOFF.md`) or the board (`PASSOFF.md`). Only this session writes them.
- Where the brief says the item's file is tracked, append its `## Close-out, <date>` section
  there: what changed and why, what is now fixed, which questions it answered, and what is
  left owed. Otherwise put that text in your report. It is the one record you write.
- Where the brief gives a document by an absolute path outside your worktree, read it there,
  and never write there.
- Commit on your own worktree branch, naming the exact files in both the `git add` and
  the commit. The merge into the base and the push are the land step's (step 6), which this
  session sends you after sign-off. If a hook blocks the commit, print the two commit
  blocks, do not work around it, and make the patch the coordinator can verify:
  run `git add -N` on each file the change adds, then
  `git diff --binary HEAD > <patch>`. List in your report every file the change adds.
- Before the first gate, run the fresh-checkout recipe in the repo's working standard, and bring
  the worktree to the base branch: from your worktree's own directory, run
  `git merge --ff-only <base>` as one plain command, with the branch name written out, never
  through a shell variable or `git -C`. A worktree can start from a stale base, and its gates then
  report on old code.
- Never retry a call that was denied. Report it.
- Return one compact record of revision or patch, changed and added files,
  check results and evidence paths, remaining gaps, claimed identifiers and
  decisions. Point to durable output. Keep private data out of the record.

At review, repair and landing, send the decision needed and what changed
since the last handoff. Keep acceptance, authority, open risks, revision,
evidence and remaining limits available even to a fresh worker. Link long
logs and verify access. Use existing runners for predictable checks and
wait for completion. Inspect failures and missing or inconsistent evidence.

Relay only for a real context, capacity or availability limit. Preserve the
candidate, remaining work, evidence, risk, deadlines and counters. Resume the
same builder when possible. A fresh worker uses its own worktree and the
assigned model and effort. Account for the prior commits before continuing.
Do not count files read as exhaustion. Never reset a stopped search.

## 3. Review the result

Compare the actual change and added files with the outcome. For each
material failure, check other ways the same requirement could fail before
returning a verdict. Report related blockers together. Reassess risk
after implementation. Check file ownership and number collisions. Run
`python3 ~/Developer/zach-short/claude-home/scripts/test-weakening.py <base> <head>`
on the exact committed candidate even when no separate reviewer is needed.
For a patch use the working-tree form with only the base in an isolated copy
that includes added files. A tool error leaves the check unverified.
Investigate removed tests, new skips and changed gates. Preserve any independent
review of test integrity. A passing build cannot excuse weakened proof.

For routine and standard work with adequate evidence and no mandatory
review, record the check and reason, then go to step 4. A Default builder,
a reported count, a large diff or a relay alone does not require an auditor.
Escalate any consequential risk, unexplained coverage loss or unsupported
performance claim. Collect missing evidence once instead of starting a new
review. Keep claims without proof unverified. A missed stretch alone never
blocks acceptance.

For significant risk use one independent qualified reviewer. For critical,
Deep, owner-designated load-bearing or explicitly Deep-review work, keep
independent Deep review. Follow any stricter project requirement. Never
downgrade for a ceiling. Hold the row when required authority or expertise
is unavailable. A stricter owner request for review of all rows still applies.
Use an isolated `auditor` with explicit model and effort for an independent
review. Include the risks that justify it. For a repair use step 4.

Give the reviewer the item's done-when (the gate commands, and the proof a green gate cannot give), its
"What is fixed" and "Not in scope", the builder's worktree path and branch, the patch path, the
base branch's name, the absolute paths of the documents step 2 found untracked, and the following constraints.

- Before anything else, from your worktree's own directory, run
  `git branch -m row-<N>-audit` as one plain command. If git refuses because the name exists, add
  `-2`, then `-3`, until it takes. Report the name that took; it is your branch everywhere below.
- Do not edit the ledger (`HANDOFF.md`) or the board (`PASSOFF.md`), and never write the builder's worktree.
- Bring your own worktree to the base branch with `git merge --ff-only <base>`, run from your
  worktree's own directory as one plain command, then reproduce the change there.
  Take it from the builder's branch: from your worktree's own directory, run
  `git merge --ff-only <the builder's branch>` as one plain command. Where the builder
  reports that a hook blocked its commit, do not merge:
  run `git apply <patch>`, then `git add -N` on each file the builder listed as added.
  Never run `git -C` on the builder's worktree: worktree isolation refuses it. Where the change
  does not apply, report the command's output, and never copy files across by hand.
- Match gate evidence to the candidate, inputs, command and environment.
  Reuse valid output. Rerun checks whose evidence is missing or invalid, plus
  mandatory independent checks. Identify each result and any coverage change.
  Use the recorded test-weakening result for the same diff or run the check
  in step 3. An unexplained removal or skip blocks. Judge a gate configuration
  change on its effect.

- Return one of: clean, non-blocking findings, or blocking findings, each with a citation.

Check the reviewed revision, diff and gate evidence against the builder's
record. Ask the same reviewer once for any missing evidence. If it is still
missing, hold the affected claim or required gate. A different revision needs
evidence for the change. Preserve the reviewed branch until landing.

## 4. Sign off

- **Clean or non-blocking.** Record model, effort, candidate, risk, verdict,
  remaining findings and any Deep authorization once. The tracked item gets
  this entry at landing. For an untracked item the coordinator writes the
  record. Use the project's close-out format and ledger after landing only.
  A technical pass is separate from requested owner review.

- **Blocking findings.** Return all material findings together to the original
  builder. Include the observed failure and acceptance requirement. Request
  a focused regression check and affected neighboring behavior. Keep the
  method open. Have the original reviewer verify the correction when review
  is required. If unavailable, supply an equally qualified independent reviewer
  with the previous verdict and changed diff. Preserve any fresh-review mandate.
  Repeat broad review only for a material change of scope, risk, invalidated
  evidence or an explicit gate. Record the reason. Close only verified findings.
  Stop after two repair rounds or an earlier cap. Hold remaining blockers
  with the evidence and next decision. Do not loop on optional improvements.

## 5. Several items at once

Only items in different lanes whose "Files it owns" do not overlap, checked across all of them at
once, not in pairs as you go. Their step 2 Agent calls go out in one message. From there each
item's loop is independent.

## 6. Land it

Check authority first. If the owner wants to try the candidate before
landing, or landing is otherwise held, record the reviewed revision as
pending. Keep it available. Do not merge, push, close, clean or unblock
dependents. On release confirm the candidate and approvals still match.
Respect local-only and no-push instructions throughout.

When landing is authorized, send the relevant instructions below to the builder
in its worktree with the base name, sign-off and required gate list.

1. Where the item's file is tracked, append these sign-off lines to its close-out section:
   <the lines step 4 wrote>. Commit that file alone, naming it.
2. From your worktree's own directory, run `git rev-parse HEAD` and keep the hash. Then run
   `git merge --no-edit <base>` as one plain command, with the branch name written out. A
   fast-forward and a merge commit are both right.
3. On a conflict within the allowed files preserve both intents, recheck affected
   findings and gates, then `git add` the resolved file,
   run `git commit --no-edit`, and say which file and how. On a conflict in any other file, run
   `git merge --abort` and report the file list: that is an undeclared overlap, and the row is
   held.
4. Record the final revision. Reuse gate output only for the tested tree and
   unchanged inputs, command and environment. A metadata-only commit can
   reuse a check if its inputs are provably identical. If the base moved,
   check integration and rerun affected checks. Rerun all mandatory landing
   gates and the full set if impact is uncertain. Refresh dependencies when
   required. Never treat skipped or unavailable checks as passes.

5. Report the final revision, check results or valid evidence references,
   and a clean `git status --porcelain`. Preserve artifacts needed for review.

If a builder cannot complete landing and the budget allows it, preserve its checkout.
Use a
worktree of your own: from the primary checkout, `git worktree add <a fresh path> <the builder's
branch>`, run steps 1 to 5 there with `git -C <that path>`, step 1 only where the pass-off does
not say the lines were committed, and remove that worktree in step 7.

Confirm all required gates passed on the landing candidate. A red gate goes
to the existing repair budget in step 4. A required check that cannot run
holds landing. Record optional gaps. From the primary checkout fast-forward
only the reviewed branch with `git merge --ff-only <branch>`. If the base moved
again, refresh once and recheck the affected behavior. Hold a second conflict.
Never force or rebase. Follow authorized publication rules. A refused push
stops later pushes. Report local and remote state separately.

Record only the actual outcome. Use the project's board vocabulary, including
the landed hash for COMMITTED. Keep unlanded work pending. Preserve the
review candidate, any unreleased artifacts and required evidence before cleanup.

## 7. Remove the worktrees this run made

Retain any checkout needed for owner review, recovery or unique artifacts.
For this run only, remove each other finished worktree: every builder, auditor and relayed pass that came
back with a worktree path and a branch. The branch is the name its report gave, never the
one the Agent tool returned. A
subagent's worktree outlives it, and nothing else removes it. Run each check from the primary
checkout, with `git -C`; never `cd` into a worktree, because one you stand in cannot be removed.

```bash
git merge-base --is-ancestor <branch> <base>
git -C <worktree> status --porcelain
```

Remove it only when the first exits 0 (the base holds every commit on the branch) and the
second prints nothing (no change and no untracked file):

```bash
git worktree remove <worktree>
git branch -d <branch>
```

Never add `--force` and never use `-D`: git refuses to remove a dirty worktree or to delete an
unmerged branch, and that refusal is the check. Never remove a worktree this run did not
make, because a worktree just added for new work is clean and its branch is merged too.
The merge happened in the land step; this step only removes. Keep every other worktree, and
report each one in one line with its reason: a commit the base does not hold, or uncommitted
files. That worktree stays until its work is committed and merged, then goes by the same
checks. Ignored files such as `node_modules` and `.env` go with a worktree when it is removed.

## Why this session stays small

Every subagent starts with no memory of an earlier call and keeps its working context to itself.
Only its final report crosses back, so this session collects a few short reports per item and
never a transcript. If this session runs long across several items, measure it with
`personal-config context --sentinel "<a phrase from this conversation>"`, and land at the working
standard's context budget instead of running into a compaction of its own. Under
`/autopilot`, that skill's own rule on this session's context governs.
