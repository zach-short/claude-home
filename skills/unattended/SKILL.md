---
name: unattended
description: Use when the owner explicitly requests an overnight run or a batch to run while away. Exclude discussion, planning and audits of previous runs.
---

## Start

Write one private run file outside Git. Record the goal, authorized items, base, decisions, limits,
cutoff for new work and stop time. Reserve time for integration, review and all required checks.
Add no items. Follow the project's permissions. Merge, push or deploy only if the run file allows it.

Check disk capacity with `wk disk check` where available. Record free space, active work, the
check queue, usage remaining and other heavy jobs. Check required local ports and access before
launch. Limit parallel checks and their internal workers to available capacity.
Set one limit for the whole run, including nested agents. Start
with at most three active workers across all areas. Give each builder its own `wk` worktree.
Leave another session's files alone. Keep deliberate faults in disposable fixtures.

## Assign work

Default to **Sonnet at low effort** for routine overnight work. Set the model and effort
explicitly at launch, including for nested tasks. Respect the owner's choices and host limits.
Use the equivalent capability on other hosts. If a selector is unavailable, use the host default
for that setting and record the limitation. Use included usage only unless the owner approves
extra cost. Never switch providers or use an API key as a fallback without permission.

| Assignment | Model | Effort |
|---|---|---|
| Extract facts, count items or inventory named files when a local command alone cannot do it | Haiku | Low |
| Reproduce a fault, follow a walkthrough, make a straightforward change or review an ordinary patch | Sonnet | Low |
| Implement complex changes, trace a race or investigate a failure across components | Sonnet | Medium |
| Independently review critical changes or resolve a difficult question that remains open | Opus | Medium |

Use a command for deterministic checks. Verify extracted facts against the source. Haiku can
identify a file or quote a rule. Assign interpretation, release decisions and judgments about
blockers to a reviewer with the appropriate risk level. Require evidence for each blocker.
Distinguish a missing test from a demonstrated defect. State when the source cannot answer a question.

Give each worker one bounded question, the relevant files and the acceptance cases. Reuse verified
evidence for the same tree. Check fixtures, permissions, instructions and capacity before retrying.
If reasoning is the problem, move routine work to Sonnet medium, then unresolved work to Opus.
Reserve high effort for a specific question still unresolved at medium. Change one setting at
a time and record what the escalation found. Retry only after a change in evidence, conditions
or approach.

## At each handoff

1. Record the task, risk, agent, requested and observed model and effort, start and end, base,
   patch, result tree, proof, check exits, skips, wait time, review findings, repairs and outcome.
   Record unknowns explicitly. Save each result immediately. Use private local records only.
2. A fresh reviewer must independently check payments, sign-in, privacy, migrations and deletions
   at the critical review level. Test relevant failure cases, including retries after a lost reply,
   restore from older data and an offline save. Use local test data.
   Repair blocking findings and repeat review. Review conflicts on the joined tree.
3. Give the joined build the next check slot. Before each group, at morning handoff and
   before any authorized extension, repeat the capacity check. Record the fraction of checks that waited over a minute in the last
   hour. Use current disk reservations and queue trends. Avoid a fixed free-space threshold.
   If disk admission closes or the queue grows, stop adding builders. Finish current work,
   review and archive results. Recheck capacity before expanding. Increase by one worker at
   a time only when checks keep up and the joined build has capacity.
4. Archive each completed group promptly. Save the base, patch, untracked work, unique
   commits, logs and review before releasing a copy.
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
above the starting point, repeated work and escalations that found a new defect.
Compare usage per accepted task, including review and repairs. Keep input, cache writes, cache
reads and output separate. Never infer subscription savings from tokens or list prices alone. Check what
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
It excludes parent agents. Token counts use the last observed usage per message ID in each log.
Missing counters are unknown. Check for missing sessions, unrelated activity and unreadable rows
before comparing usage.
