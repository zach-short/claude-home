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
- Share after reset: up to 50 percent of next week's limit, collectively, for all sessions.
- Use the provider's dated weekly reset. If the windows have different resets, use the later
  one. An ambiguous date or a clock time without a date is unknown.

## Steps

1. Record Unix seconds with `date +%s` immediately before calling
   `mcp__ccd_session_mgmt__get_usage`. Request a fresh reading. Record the original
   measurement time, or use the time just before the call if the fresh result has no
   timestamp. Never reuse a cached sample. Use null for each missing or invalid value.
2. Run `python3 -IB schedule.py` in this skill's directory with one JSON object on stdin.
   Supply `now` (current Unix seconds), `read_at`, `weekly_all`, `weekly_fable`,
   `reset_at` and the previous `held_until`. Use Unix seconds for dates and percentages
   used from 0 to 100. Start with `held_until` null for a new watch. Zero means a stop
   with an unknown reset date. Keep the returned boundary and the IDs this guard
   actually stopped for the next check. If that record is lost, report the gap.
   Never infer permission to resume a session from an empty record.
3. On the mini only, run the writer from `~/Services/home-bridge`. For a fresh,
   complete pair, pass the original measurement time and both measured percentages,
   including values at or above 95. Replace the arguments below with numbers.

   ```sh
   python3 -m bridge.usage_write --read-at <epoch> --weekly-all <percent> --weekly-fable <percent>
   ```

   If either value is missing, the sample is outside the last 180 seconds, the helper
   fails or its action is `hold`, record an unavailable check instead. Use the time
   of this check. This command writes no measured percentages.

   ```sh
   python3 -m bridge.usage_write --read-at <check-epoch> --unavailable
   ```

   Report any write failure. A previous reading can remain valid for 15 minutes.
   Never let a failure suppress a required stop. If the helper fails, stop
   on a known fresh high reading. Keep a pending future boundary or set
   `held_until` to zero for that stop. Otherwise wait with the previous
   record intact. Never resume after a helper error or failed publication.
   Keep the previous stop record if a resume cannot proceed.
4. Follow exactly one action. Use no local time-of-day rule.
   - `stop`. Call `mcp__ccd_session_mgmt__list_sessions` with `limit: 50`.
     For each currently running session except this coordinator, call
     `mcp__ccd_session_mgmt__stop_session`. Add successful stops to the
     saved IDs. Keep earlier IDs across repeated stops.
     A single fresh window at 95 percent or higher requires this action.
   - `hold` or `watch`. Leave session states unchanged.
   - `resume`. Require a fresh sample at or after the recorded reset, both
     windows below 95 percent and a new future reset date. Call
     `mcp__ccd_session_mgmt__list_sessions` again. Use
     `mcp__ccd_session_mgmt__send_message` once per session this guard stopped
     that is still stopped. Say the weekly limit reset, the session may resume,
     all sessions together may use up to 50 percent of the new week and they
     must stop at 95 percent. Record each result. Report uncertain delivery
     without repeating a message.
5. Schedule the next check in 180 seconds, including after a missing reading,
   error, stop or reset. If scheduling fails, report that monitoring has stopped.

## Rules

- Never change any session's permissions, settings, or CLAUDE.md.
- Never send a stop message to a session that is not running.
- Report each usage reading in one short line.
- Refresh the session list before any action. The saved IDs only identify
  sessions this guard stopped. An absent session has no confirmed state.
