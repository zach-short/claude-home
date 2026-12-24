---
name: unattended
description: Use when the owner explicitly requests an overnight run or a batch to run while away. Exclude discussion, planning and audits of previous runs.
---

## Start

Write one private run file outside Git. Record the goal, authorized items, base, decisions, limits,
cutoff for new work and stop time. Reserve time for integration, review and all required checks.
Add no items. Follow the project's permissions. Merge, push or deploy only if the run file allows it.

Check disk capacity with `wk disk check` where available. Record free space, active work, the
check queue and other heavy jobs. Set one limit for the whole run, including nested agents. Start
with at most three active workers across all areas. Give each builder its own `wk` worktree.
Leave another session's files alone. Keep deliberate faults in disposable fixtures.

## Assign work

Choose by the decision the task needs. Use these starting points when supported. Respect explicit
model choices and host limits. Use the host default if there is no selector. Never switch providers
or spend extra credits without permission.

| Task | Starting point |
|---|---|
| Count, extract or list facts from named sources with a checkable answer | A local command first, then Haiku at low effort if interpretation is needed |
| Reproduce a fault, make a bounded repair, run a walkthrough or review an ordinary change | Sonnet at medium effort |
| Resolve a disputed invariant across components or review a change with serious consequences | Opus at medium effort |

Use equivalent roles on other hosts. Give a stronger model a specific unresolved question.
For a hard reasoning problem, raise effort one step or change model, one variable at a time.
Check the fixture, instructions, permissions and queue first. A blocked check needs no model upgrade.
Keep the first attempt and record why a retry was necessary.

## At each handoff

1. Record the task, risk, agent, requested and observed model and effort, start and end, base,
   patch, result tree, proof, check exits, skips, wait time, review findings, repairs and outcome.
   Record unknowns explicitly. Save each result immediately. Use private local records only.
2. A fresh agent must independently review payments, sign-in, privacy, migrations and deletions.
   Repair blocking findings and repeat review. Review conflicts on the joined tree.
3. Give the joined build the next check slot. Before each new group and any authorized extension,
   repeat the capacity check. Record how many checks waited over a minute in the last hour.
   If disk admission closes or the queue grows, stop adding builders. Finish current work,
   review and archive results. Recheck capacity before expanding. Increase by one worker at
   a time only when checks keep up and the joined build has capacity.
4. Save the base, patch, untracked work, unique commits, logs and review before releasing a copy.
   Verify recovery in an isolated location and compare the resulting tree. Check for active users,
   shared Git objects and linked worktrees. Keep unresolved dependencies and unverified work.
   Release finished worktrees to `wk gc`. Do not remove other sessions' files or bypass protections.
5. After interruption, check staged, unstaged and new files for partial edits and deliberate faults.
   Resume from the last verified result. Repeat checks that lack a completed exit record.

## Finish

At cutoff, separate late changes. Run every required check on the final joined version and get
an independent review. If it changes, repeat affected checks and the final gates. Leave one result
to review. Stop at a limit, the stop time or when no authorized work remains. Never extend on your own.

Report accepted, held, rejected and late work, what nobody checked, remaining decisions, recovery
paths, peak concurrent activity and queue delays. Report owner time only if known.

Include a model audit. For Claude logs, run `audit.py` beside this file with the run start, end
and only the relevant session files. Match the results to the private run file. On other hosts
use available run records. Separate requested settings from observed settings. Flag simple tasks
above the starting point, repeated work and escalations that found a new defect. Check what
each agent actually did, including follow-ups. A short response or a pass cannot prove overuse.

Recommend one change for the next comparable tasks. Hold scope, base, checks and review criteria
constant. Compare time to acceptance including retries, missed faults and owner intervention.
Prefer independent review without the model label. Keep the current setting when evidence is weak.
Do not launch extra trials without authorization.

### Local Claude audit

Use the actual ISO timestamps with offsets and the parent session files for this run, including
restarts. Resolve the script relative to this skill. Keep the output in the private run folder.

```sh
python3 -B "$skill_dir/audit.py" "$start" "$end" "$session" > "$run_dir/activity.json"
```

The window includes the start and excludes the end. The script counts distinct subagent logs
with an assistant event in each UTC minute. This measures overlapping activity, not CPU usage.
It excludes parent agents. Check for missing sessions, unrelated activity and unreadable rows.
