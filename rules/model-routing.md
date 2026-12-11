<!-- personal-config v0.9.0 · 2026-11-06 · config c88989b6 · standard v2.2.0 · adapted -->
# Run the model the task asks for

**Before starting any task that names a model, check your own model against it.** Tasks are
assigned a model on purpose — a board's Model column, a pass-off prompt's `**Model: X**` line, a
skill or a doc that names one. The assignment is a deliberate choice, not a preference, so
running the wrong model on it silently is the failure it exists to prevent.

Do this check **first** — before reading the codebase, before planning, before writing anything.
If they match, say so in one line and carry on.

If they do not, pick one of these two, never a third:

1. **Delegate it, in session — for a review or a sweep.** Spawn a subagent with the model
   parameter set to the assigned model and hand it the whole prompt. This file is the
   authorization to do that without asking first. Relay what comes back. Where the harness can
   switch the session's own model instead, that is fine too when the whole session should change.
2. **Stop and hand it off — for a build.** Do not start the work. Write a pass-off prompt
   carrying everything this session established — what was read, what was decided, what was
   ruled out and why, and any files already touched — say plainly which model it is for and why,
   and tell me to run it there.

Prefer 1 when the task's whole output is a verdict or a list — a subagent keeps only its final
text, which is all a review or a sweep produces. Prefer 2 when the task builds, needs my
decisions along the way, or when the context already built is worth more than the work; a Deep
subagent never builds, because the boundary discards the sustained reasoning that tier is for.
One exception, and only one: a Deep row may be built by a Deep subagent when I named that row
myself, by running `/delegate` on it or by lifting its hold at the start of `/autopilot`, and
that build then gets an independent Deep review.
Never do the work yourself on the wrong model, and never quietly downgrade an assignment because
the task looks small from here — "it turned out to be simple" is a judgement only the assigned
model gets to make. If an assignment looks wrong, say so and ask; do not overrule it.

Two rules about subagents, from getting this wrong: **a subagent spawned into the shared
worktree will edit source even when asked only to review** — give anything analytical its own
worktree and check the diffstat when it returns. And **never let a subagent inherit the
session's tier for read-and-report work**; pass the model explicitly, every time.

## The tiers

**The discriminator is: can the failure be silent?** Then: how much does the task have to find,
and how much does it have to decide? Read the table from the bottom and stop at the first row
that fits. Sizing by fear over-assigns the expensive tier.

| Tier | Model | Use for |
|---|---|---|
| Deep | Fable 5.2 | Only where a mistake compiles, passes every gate and a person's test, and is wrong in production: money paths, sync and merge rules, a notification that must never send. Prefer one narrow Deep review of a short load-bearing path over a whole Deep phase. |
| Default | Opus 5.5 | The task has to find a cause or choose between designs, and a wrong answer would look right until a person tests it: a stale cache, a flow or auth change, a new shared primitive, a scope or design document, the lead of a multi-lane row. The fallback when no lower row fits, never the first pick. |
| Mechanical | Sonnet 5.5 | The change is clear but the task has to place it, or it spans several files, and the whole check is the gates and reading the output: the same fix on two platforms, a removal a grep proves safe, a copy move into a shared module, a sweep, a ratchet edit, doc reconciliation. |
| Light | Haiku 5.5 | The task states the change and the place. Nothing to find, nothing to choose, and a gate or a picture shows a wrong result at once: a spacing or token value, a string given in full, a one-file rename checked by a grep, a read-only report. |

The main thread runs Opus 5.5 by default. A session moves to Fable 5.2 only for a Deep row or
a Deep review, and returns to Opus after it.
