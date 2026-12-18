---
name: autopilot
description: Coordinate related changes, user review, feedback and the next iteration. Run a bounded board queue when the owner requests one. Resume from the approved scope and last candidate.
effort: medium
disable-model-invocation: true
---

# /autopilot

Read `~/.claude/reference/start.md` and `~/.claude/reference/sweeps.md`. Use the requested outcome as the unit of
work. Preserve explicit model assignments, project rules and limits. This skill
has two uses. Choose from the request without asking for a mode.

## 1. Start or resume

For a list of changes, work in this session on that list. Include an owner review
point after the combined result. Use the shared sweep agreement even without a
board, Git, timer or subagents. Keep one simple change direct. Use sections 3,
4, 7 and 8 as applicable. Do not create a board, launch a timer, run a repository
audit or archive work just because someone asks for several changes.

For an explicit board or unattended run, identify the requested outcome, rows
and exclusions. A bare invocation can resume work the owner asked to continue.
A pending review still needs feedback or a release decision. If there
is no identifiable scope, ask for the goal. Never infer the whole backlog.
Use the remaining sections for board execution. Running this workflow does not
grant new tool, model, publication, cleanup or deployment authority.

Use the primary checkout for board writes. Confirm that it is first in
`git worktree list`. Read PASSOFF.md, HANDOFF.md, active worktrees and the
latest relevant run. Only this coordinator writes the board and ledger.
Never race another coordinator. Preserve dirty files and outside reservations.
On resume reconcile the checkpoint with current commits, workers and holds.
Do not repeat a launch, approval or completed check.

Load `/delegate` once for board rows or parallel workers. Use its model and
effort rules on each Agent call, including reviewers, scope and relays. Default
coordinator effort is medium. Preserve the active setting and report any
unavailable control. Use isolated worktrees. Keep existing roles on resume.

## 2. Eligible work

A row must be OPEN, in scope, authorized and ready. Earlier rows in its lane
must be COMMITTED, SUPERSEDED or SETTLED AS NO. Local prerequisites must be
committed and landed on the actual base or confirmed folded. For an old DONE
entry verify the code commit, not a board edit or sign-off. Record the branch
if it has not landed. A pending branch cannot unblock a dependent build.

Read external boards at their stated paths on each relevant wake. Honor their
completion vocabulary and archive rules. A missing entry counts only when a
fold is confirmed or the board convention confirms absence from both table
and item folder. An unreadable board, live claim, missing model, unresolved
owner gate or overlapping path holds that work. Never infer a completed hold.

Check the whole launch set against open reservations, active workers, dirty
paths, shared contracts and test devices. Include directory and cross-board
overlap. Prefer the owner's priority, then work that unblocks the outcome,
then the lower row number. Skip blocked dependencies and continue independent
work. Respect explicit scope-first and Deep holds.

## 3. Recommended settings

Read the current instructions and approved project preferences. Apply safe
recommended choices directly. State the selected scope, review point and caps
in a short update. Do not ask the owner to confirm routine settings. Allow
overrides at any time. Explain only consequential exceptions. Skip answered
questions. Batch outstanding owner decisions with a recommendation, why it
helps and the tradeoff. Honor explicit "Ask before building" and "owner's call"
gates. Hold affected work when the owner is away.

For a requested unattended run, check the clock with `date`, timer availability
and usage source. Use a shorter existing limit first. Default launch limits
are eight hours, six active agents with at most four builders, and the scoped
queue only. Reduce concurrency for contention. Apply any stated row cap.
With measured usage, stop launches at 25 weekly percentage points consumed
and freeze at 75% of the five-hour window. Shared windows have joint limits.
With no reading, state "usage unknown" and enforce the time or row limit.
When a measured cap is required and unavailable, hold. Do not assume a reset.

Default to no optional audit, no Deep lifts and no broad cleanup. Honor named
mandatory reviews and model ceilings. Only the owner may lift a Deep build.
A project preference cannot lift a hold. An explicit later owner decision
can release only the named gate in this run. Check other limits again. Do not change settings to avoid a
permission prompt. If an approval, budget or necessary target is missing,
ask only for that decision. No automatic increase in effort or concurrency.

## 4. Checkpoint

For a board run use `docs/incomplete/autopilot-YYYY-MM-DD/STATE.md` with the
next free suffix for a new run. Reuse the folder for the same active run.
For a conversation use the lighter record in the shared agreement. Keep
absolute times with zone. Keep sensitive data out of tracked records.

Keep the run goal and candidate, caps and remaining budget, confirmed standing
orders, optional audit state, owner decisions and reversals, queue, external
waits, holds, agents and worktrees, and the next safe action. Record each
return once with model, requested effort, revision, changed paths, evidence
location, verdict, repair count and unresolved risks. Keep links to long
reports. Record measured readings or unknown, owner requests and response
times. Preserve required project and experiment fields. Do not duplicate logs.
Save changes promptly. A timer wake with no change needs no separate commit.
Group routine state commits with the next related board change or close-out.
Publish claims, releases and holds before other sessions rely on them.
Preserve mandatory commit points. On interruption check unpublished state,
live activity and the last confirmed effect before dispatch.

## 5. Launch

Only if the owner selected discovery and `docs/audit-lanes.md` exists, load
`/audit` first. Pass the selected lanes, scope and earlier stop. If unavailable,
report that gap. After discovery read the board again. New rows require the
same scope and authority as existing ones. Discovery alone authorizes no build.

When the owner supplies feedback during a board run, attach it to the
affected outcome. Group new authorized work into a board entry only where
project rules require one. Do not convert a question into a row. Never change
the acceptance target of an in-flight experiment.

Keep a row together by default. Split only if independent outcomes can be
verified separately and the benefit outweighs integration and review. Keep
Deep and explicitly whole work intact. For a real split use `/passoff` for
unique child rows and non-overlapping ownership. Retain the parent as the
integration row after its children land. Record original ownership and base,
give the parent the combined acceptance check and review the full change.
Share the original limits and count the parent once. Never use a split to
avoid a gate.

For scope-first work, resolve the scope under `/scope` before building. Use a
Default worker for substantive planning. Keep any required document, approval
and independent review. Record the decision and its authority before release.
Leave owner decisions open for the review batch. Never auto-approve a design.

Claim eligible rows before launching through `/delegate`. Respect file locks
and repo slots. One heavy job at a time per shared resource, including a
specific simulator even across slot classes. Wait through the slot mechanism.
Never kill or resubmit active or queued work. After a terminated check,
preserve its output and diagnose the cause. A corrected run needs a free
resource and remaining budget. Never retry a denial or reopen a spent budget.
When ownership is uncertain, serialize checks and continue other work.

## 6. Returns and feedback

On every return, wake or owner message, reconcile changes since the last
confirmed checkpoint. Record the time, current limits and changed facts.
Use completion notices for predictable checks. Keep full evidence available
and read the relevant failure when judgment is needed. Avoid model turns
spent polling or restating unchanged logs. Route each result once through the
review policy in `/delegate`. A fix stays with its builder where possible.
Group the related results into one usable candidate. Check the end-to-end
outcome, then present the review in the shared agreement. Explicit review
before merge, push or release holds those steps. Pending local work remains
separate from landed work. Never remove work reserved for review.

For a reversible implementation question within scope, choose the supported
recommendation and record the reason. Use an assigned independent specialist
when the risk requires it. Hold consequential owner choices, unanswered gates
and changes of authority. After three unresolved builder questions on a row,
hold it with the precise decision needed. Let independent rows proceed.

Answer questions about the candidate without silently starting edits. When
the owner requests revisions, record the changes against that candidate,
retain accepted behavior, reconcile changed files and run the next sweep.
Keep the same caps. After a run ends, a new authorized run may link its
predecessor but cannot reset a closed search. No idle polling during review.

While the scoped unattended run is active, check deadlines and budgets before
every launch. On an actual timer use one wake source. ScheduleWakeup may wake
after 1800 seconds while running or 3300 while waiting for a known reset,
bounded by the deadline. Handle agent returns immediately. Restore missing
skill context from the active record. Never install a second loop. Without a
timer, work while the session is active and checkpoint before it ends.

## 7. Stop

At the first cap stop new launches. Finish authorized in-flight verification
within remaining limits. Never start another repair past a cap. Preserve the
verification reserve. At a usage freeze suspend new work until a confirmed
reset within the deadline. Track cumulative spend across resets without
subtracting a usage drop. If a required reading is lost, hold the affected
work. Finish the authorized audit report on a stop.

Stop when scope is complete, the owner pauses, review is due or nothing
eligible remains. Wait for external changes only when specifically requested
with a working timer and deadline. Write a checkpoint, cancel this run's wakes
and say what remains. Never keep workers busy by inventing work.

## 8. Close or pause

At a review point show the candidate, a concise change summary, what to try,
remaining evidence gaps and the few decisions that matter. Preserve it until
feedback. Do not start the next batch from silence.

For a finished board run write RUNDOWN.md beside STATE.md. Summarize accepted,
pending and held outcomes, candidate locations, evidence, verified findings,
conflicts, authorization decisions, budget, first-pass results, outstanding
risks and next actions. Link the state for details. Record landed revisions
and push results separately. Update HANDOFF.md and board statuses only for
real outcomes. Follow project commit and publication rules for tracked files
by name. Use `/clean-up` only when authorized, with its own gates. Keep any
unmerged work or private evidence needed for follow-up. No external message
without specific authority.

## 9. Worker boundaries

Include the shared outcome, constraints, remaining limits and proof in every
fresh brief. Carry a single optimization counter across relays. Respect
`~/.claude/rules/outcome-first.md`. A stretch miss alone cannot hold a row.
Keep the coordinator in the primary checkout. Workers operate only in their
own checkout. Stop affected work on denied actions, missing private inputs
or an ownership conflict. Do not start, stop or restart outside services.
