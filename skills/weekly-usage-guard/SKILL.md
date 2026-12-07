---
name: weekly-usage-guard
description: Watch the weekly Claude usage limit from a coordinator session. Force stops all running sessions at 95 percent, then resumes them after the weekly reset. Use when the user says "watch the weekly usage", "usage guard", "stop at 95", or "resume after reset". Must run on Haiku.
model: claude-haiku-5-5
metadata:
  type: project
---

# Weekly usage guard

## Model rule

This skill runs on Haiku only (claude-haiku-5-5). Before any step, check the current model.
If the model is not Haiku, stop and say so. Do not run the steps on another model.
You may delegate one check to a subagent with the model parameter set to claude-haiku-5-5.

## Inputs

- Threshold: 95 percent of the weekly limit. Either "Weekly · all models" or "Weekly · Fable" counts.
- Resume time: 3:01 AM Eastern, the weekly reset.
- Share after reset: up to 50 percent of next week's limit, collectively, for all sessions.

## Steps

1. Call `mcp__ccd_session_mgmt__get_usage`. Note both weekly percentages and the reset time.
2. Call `mcp__ccd_session_mgmt__list_sessions` with `limit: 50`. Keep the rows where `isRunning` is true. Do not stop the coordinating session itself.
3. If either weekly window is at 95 percent or higher:
   - Call `mcp__ccd_session_mgmt__stop_session` on every running session from step 2.
   - Schedule a wakeup for 3:01 AM Eastern at the weekly reset.
4. If both weekly windows are below 95 percent and the time is before 3:01 AM Eastern:
   - Schedule another check in 180 seconds.
5. If the time is 3:01 AM Eastern or later:
   - Send each stopped session a message with `mcp__ccd_session_mgmt__send_message`.
   - The message says the weekly limit reset. It says the session may resume. It says the session may use up to 50 percent of next week's limit collectively, and must stop at 95 percent.
   - End the guard.

## Rules

- Never change any session's permissions, settings, or CLAUDE.md.
- Never send a stop message to a session that is not running.
- Report each usage reading in one short line.
- The session list changes. Always use step 2, not a saved list of IDs.
