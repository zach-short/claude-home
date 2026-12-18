---
name: autopilot
description: Coordinate a requested sweep of related changes, deliver one reviewable version and carry feedback into subsequent iterations. Use for a batch, a selected project queue or a continuation of an active sweep. Keep individual fixes, advice and prompt writing in their own scope.
---

# Autopilot

Read `~/.claude/reference/start.md` and `~/.claude/reference/sweeps.md` and the project instructions. Use the same
outcome, risk, review and feedback rules as Claude. If the shared reference is
unavailable, locate it in the user's claude-home checkout before proceeding.

Work on the requested changes in this conversation by default. Read the current
board and run state if present. Never take over another coordinator's rows.
Honor model assignments, file reservations and required approvals. Run directly
unless delegation is authorized and supported. Use isolated workers for parallel
writes. Keep a single owner for shared files and test devices. Hold any item
that requires unavailable independent review. Keep other eligible work moving.

For a requested board run, identify the authorized rows or goal and stop condition.
Reuse recorded preferences. Never assume permission for the whole backlog.
Read live dependencies across boards. A dependency that requires landing stays
blocked until the prerequisite lands. Record the current candidate and remaining
budget before leaving a checkpoint. Obey host controls for worktrees, scheduling
and commits. Do not emulate Claude commands or promise background work without
a running mechanism.

Keep routine work small as specified in the shared agreement. Save each
return once. Group routine checkpoint commits when safe. Wait for checks
without repeated model calls. Preserve complete logs and pass only relevant
evidence and changed facts between phases. On first review, check related
failure cases together and verify that tests exercise the intended behavior.
Retain all mandatory checks, independent reviews and original limits.

Show one result to try. Preserve the review period. For the next batch, use the
owner's answers and recheck only the affected behavior plus required gates.
Finish when the requested result is verified, the owner wants to review, a cap
is reached or no authorized work remains. Report any blocked work and why.
