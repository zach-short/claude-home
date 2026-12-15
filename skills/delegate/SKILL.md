---
name: delegate
effort: medium
description: Build one ratified board row or planned phase with a builder subagent and a separate auditor, each in its own worktree on the right model, then sign it off. Use when a row has cleared its gate and you want it built, reviewed and recorded without opening a new session.
---

<!-- personal-config v0.9.0 · 2026-11-06 · config c88989b6 · standard v2.2.0 · adapted -->

# /delegate

Runs one item that has already cleared its gate to done: claim it, build it in a subagent, audit
the build in a second subagent, and sign it off, with no person opening a fresh session or pasting
a prompt across. It drives the working standard's rules on model selection, the context budget,
parallel sessions and closing work. It replaces none of them.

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

- **The item has cleared its gate.**
  On the board (`PASSOFF.md`): an `OPEN` row with a model and a written prompt, every item
  its "Waits on" names `COMMITTED` or gone from the table at a fold (a `DONE` item is built
  but not yet committed, so wait for its commit), and no "scope first". Otherwise
  stop and run `/scope`.
- **Open owner questions are asked here**, in chat, in one batch, before step 1. A subagent cannot
  reach the owner, so a question is never handed to a builder to guess at. Under
  `/autopilot` its opening round asked them, and a row whose questions it did not reach is
  held.
- **Time the owner's attention**, from the message that typed `/delegate` to the sign-off. Read
  the time from `date` when each owner message arrives, and before you post each question to the
  owner, and write each as an absolute time with its zone. Step 4's record, or a hold's dated
  note, then ends with one **Owner** line: the owner's messages counted, each with its time, and
  for each answered question the time it was posted, the time of the answer and the whole
  minutes between them, summed. A hold that writes no note posts the line in chat. Where step 5
  runs several items, each message goes on the line of the item it concerns, and a message about
  several goes on the first one's. Under
  `/autopilot`, each time goes under **Owner** in the run's state file when it arrives,
  and the row's record has no **Owner** line: the run's rundown counts them.
- **A Deep item is held** unless the person typed `/delegate` on that item in this session, or lifted it in
  `/autopilot`'s opening round.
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
  scratch or temp directory. The auditor in step 3 reproduces the build from it.
- Write the base branch's name and the patch path where the rules below say `<base>` and
  `<patch>`.
- Pick the branch name, `row-<N>-build`, and write it where the rules below say `<name>`.
  Worktree isolation names every subagent branch `worktree-agent-<random id>`, and a list of
  those says nothing about what each one holds. The worktree's folder keeps its `agent-` name,
  so a cleanup that finds worktrees by their folder name still finds it. From here on, a
  subagent's branch is the name its report gives, never the one the Agent tool returned.

Its brief opens with this template, filled in, then the item's own prompt in full, then the relay
contract below, then these rules:

```
Goal: <who must be able to do what, including the hard case>
Approach: Choose the method within the constraints. Treat proposed causes as leads.
Stretch: <ambitious result separate from acceptance, with the remaining budget>
Files it owns: <paths>
Facts already established: <what the parent read or decided, with paths and lines>
Acceptance check: <exact gate commands, and the proof a gate cannot give>
Not in scope: <list>
Report: diffstat, gate commands with output, files added, open questions. At most 60 lines.
Turn limit: <n> (stop and report at the limit)
```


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
  session sends you after the audit. If a hook blocks the commit, print the two commit
  blocks, do not work around it, and make the patch the auditor works from:
  run `git add -N` on each file the change adds, then
  `git diff --binary HEAD > <patch>`. List in your report every file the change adds.
- Before the first gate, run the fresh-checkout recipe in the repo's working standard, and bring
  the worktree to the base branch: from your worktree's own directory, run
  `git merge --ff-only <base>` as one plain command, with the branch name written out, never
  through a shell variable or `git -C`. A worktree can start from a stale base, and its gates then
  report on old code.
- Never retry a call that was denied. Report it.
- Report: the gates as run, with their output; the diffstat; the patch path and every file the
  change adds, which the auditor needs to reproduce it; what changed; what is left; any
  number claimed, such as a migration or a step; any build-level call, with its reversal; and any
  question for the owner.

The relay contract, written into the brief as it stands here:

```
Preserve required dependencies, holds and checks. Choose how to reach each outcome.
For measurable improvement, freeze the workload and tests. Measure before edits, set
the stretch before tuning and time every attempt. Consider 10x or 100x when meaningful.
Use one coordinator and counter across relays. Stop at the target, deadline, reserve,
usage cap, two consecutive misses without gain or the attempt cap (default six).
Recheck the best result. On a miss make one proof pass with independent review.
Report an unsupported bound as unproven. Include the gap, stop reason and next test.
Carry the counter, limits and evidence into any relay. Never reset or retry a closed search.

If you reach roughly two thirds of your budget signals (you have read more than about 25 files,
or you are past two thirds of the work-list with substantial work left), STOP. Do not start
another item.

Instead, make your final output a pass-off prompt for a fresh agent: which items are done and
what you concluded for each, which item you stopped on and how far into it you got, the file
paths that mattered, and the exact remaining list. Write it to stand alone. The next agent will
not see this conversation.
```

Two shapes come back. **A finished report** goes to step 3. **A relayed pass-off** goes to a
fresh builder with the same `model` and `effort`, with that prompt as its whole brief, plus the
builder rule that renames the branch, with `<name>` as `row-<N>-build-pass<k>`. Count the passes: the
sign-off names them.

## 3. Audit, in a second subagent

Spawn the `auditor` agent with its own `model`, `effort` and `isolation: "worktree"`.
Never share the builder's worktree. Use the Default tier, or Deep for a Deep item and for an item the owner named load-bearing. A Mechanical
or Light item lands on its gates with no auditor unless a trigger fires (the triggers listed
for /autopilot below, which now apply to every /delegate run). The auditor reads the diff and
the builder's gate output, runs the test-weakening script, and reruns a gate only when the
builder's report lacks its output or the base moved. Its report is at most 60 lines.
Judge the result against required checks. Accept a different valid approach. Challenge
changed workloads and unsupported claims of a limit. A stretch miss alone cannot block.
A subagent in a shared worktree edits source even when it is told only to review. Where the
repo's tier ceiling is below Deep, an item that needs a Deep review is held, never reviewed on a
lower tier.

The triggers, for every run (under `/autopilot` too, unless the owner chose to audit every row in
its opening round): a Mechanical or Light item gets an auditor only when one fires: a file changed outside its "Files it
owns", a fix round or a relay pass, a number claimed, a diffstat above `/autopilot`'s audit
trigger, a decider's load-bearing mark, or a `tests_removed` or `skip_added` line from
`python3 ~/Developer/zach-short/claude-home/scripts/test-weakening.py <base> <builder's branch>`,
run in the main checkout. Read the triggers from the builder's report, which
carries the diffstat, the files changed, the relay passes and the numbers claimed. A report
that lacks the diffstat or the file list is itself a trigger. With no trigger, step 4 signs it
off on the builder's report, with the verdict
"not audited: <tier>, no trigger", and step 6 runs its gates again where the base moved.

Its brief: the item's done-when (the gate commands, and the proof a green gate cannot give), its
"What is fixed" and "Not in scope", the builder's worktree path and branch, the patch path, the
base branch's name, the absolute paths of the documents step 2 found untracked, and these rules:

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
- Use the builder's gate output, given below, where the base has not moved since the builder
  ran its gates. Re-run a gate yourself only when the builder's report lacks its output or the
  base moved. Report each gate you ran with its output, each gate you took from the builder by
  name, and the diffstat of your worktree after the change is reproduced.
- Run `python3 ~/Developer/zach-short/claude-home/scripts/test-weakening.py <base>` from your
  worktree's own directory as one plain command, and report its output. It lists test cases
  removed, skip or only markers added, and gate config changed, including changes a hook cannot
  see (git rm, sed). Each `tests_removed` or `skip_added` line needs a reason in the builder's
  report or the item: a move, a replaced test, the owner's request. A line without one is a
  blocking finding. A `gate_config` line is a finding to judge, not a block.
- Return one of: clean, non-blocking findings, or blocking findings, each with a citation.

When it returns, check that its diffstat matches the builder's and that its verdict carries the
gate output, its own or the builder's by name. A verdict without them is not a reproduction: audit again with a fresh auditor,
once. A second verdict without them holds the item.
The auditor's branch now holds the builder's commits, so step 7 keeps the auditor's
worktree until the builder's branch is merged. Expect that.

## 4. Sign off

- **Clean, or non-blocking findings.**
  Write the record: each agent's model and requested effort, the worktree, the branch, the
  commit state (landed on <base> at <hash>, or held at the land step), the relay passes, the
  verdict, each finding as `open`, and a Deep lift as the person's call. Where the item's file
  is tracked, these lines go into the land message (step 6), and the builder commits them.
  Where it is untracked, write the whole section at the end of `passoff/<n>-<slug>.md` here,
  from the builder's report. The log line, `DONE - <date>` and the hand-back blocks wait for
  step 6's fast-forward: then add `- <date> · closed item <n>` at the end of the log in
  `HANDOFF.md`, mark the row `DONE - <date>`, and post the `/close-out` hand-back blocks: in
  chat, or into the run's state file under `/autopilot`. On a 1.x board, with no `passoff/` folder beside it, the record
  is one step in `HANDOFF.md` at the next free number, read from the file now, with the same
  lines, and the row becomes `DONE - HANDOFF <n>`.
- **Blocking findings.** Send them to the same builder with `SendMessage`, so it keeps the context
  of its own change, then audit again with a fresh auditor. At most two rounds. A third means the
  item was sized or scoped wrong, and another pass does not fix that.
  After that the row is `HELD`: its "Waits on" names the file the open findings are written in,
  and the item's file gets a dated note of what is done and what is left.

## 5. Several items at once

Only items in different lanes whose "Files it owns" do not overlap, checked across all of them at
once, not in pairs as you go. Their step 2 Agent calls go out in one message. From there each
item's loop is independent.

## 6. Land it

After step 4 signs an item off, land it: the base takes the builder's branch, gated on the tree
that lands, and the push follows. The builder does the merge and the gates in its own worktree,
because its dependencies are there and that worktree is the one place this session never runs
git. Send it, with `SendMessage`, this step as it stands here, with `<base>`, the sign-off lines
and the gate list written in:

1. Where the item's file is tracked, append these sign-off lines to its close-out section:
   <the lines step 4 wrote>. Commit that file alone, naming it.
2. From your worktree's own directory, run `git rev-parse HEAD` and keep the hash. Then run
   `git merge --no-edit <base>` as one plain command, with the branch name written out. A
   fast-forward and a merge commit are both right.
3. On a conflict in a file your item's "Files it owns" lists, resolve it, `git add` that file,
   run `git commit --no-edit`, and say which file and how. On a conflict in any other file, run
   `git merge --abort` and report the file list: that is an undeclared overlap, and the row is
   held.
4. Run `git rev-parse HEAD` again. When it prints step 2's hash and the merge reported the
   branch already up to date, the base has not moved, and the tree that lands is the one your
   gates passed on, with step 1's commit on top where it was made: skip the install line and
   the gates, and report `base unmoved, gates not re-run` with the hash your gates passed on.
   Otherwise, or where any commit but step 1's came after your last gate run, run the
   fresh-checkout recipe's install line again, then every gate below: <the item's done-when
   gates, and the repo's gate command where it has one>. A gate that cannot run here is
   reported as skipped, with the reason.
5. Report: the merge result with `git rev-parse HEAD`, each gate with its output or the
   `base unmoved` line, and `git status --porcelain`, which must print nothing.

A builder that returns a pass-off instead of this report is at its budget. Land the row from a
worktree of your own: from the primary checkout, `git worktree add <a fresh path> <the builder's
branch>`, run steps 1 to 5 there with `git -C <that path>`, step 1 only where the pass-off does
not say the lines were committed, and remove that worktree in step 7.

Then, from the primary checkout, with `git -C` and the branch name written out:

```bash
git merge --ff-only <the builder's branch>
git push
```

Never `--force`, and never a rebase: the auditor reproduced the commits that land. A report of
`base unmoved, gates not re-run` lands on the gates the builder already reported; the
fast-forward is what checks that the base still has not moved, and it is refused where it has.
A refused fast-forward holds the row with git's output as its reason; where the base moved
while the builder was gating, send the message once more first, and the second send skips
step 1, whose lines are committed already. A refused push lands the row, stops every later push
in this session, and the rundown says how far ahead the base is. A red gate goes back to the
builder as a blocking finding, through step 4's fix round. A gate that could not run here is
listed under **Not verified**.

Only now write the record: the log line and `DONE - <date>` on the board, as step 4 says. Under
this policy a row is `DONE` when its commits are on the base. Then step 7 removes the row's
worktrees, whose branches the base now holds.

## 7. Remove the worktrees this run made

Remove each worktree that is finished: every builder, auditor and relayed pass that came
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
