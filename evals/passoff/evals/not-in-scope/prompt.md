---
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
tags: [scope]
---

You are finishing a session in a marketplace repo. Use the passoff skill to write the pass-off prompt for board row 430. Write it as your reply. This session cannot write files, so do not try.

Session notes:
- Task: the seller "Week" screen shows pickup windows in UTC. Show them in the store's time zone, read from `stores.time_zone`, on web (`web/features/selling/week/`) and native (`native/features/selling/week/`).
- Rejected in this session, with reasons: storing windows in local time in the database (breaks the reminder jobs, which compare in UTC); reading the time zone from the browser (a seller who travels would see wrong times); fixing the buyer screens in the same row (they use a different formatter; that is row 431).
- House rule from the repo CLAUDE.md: never add a file to `web/services/`; every feature exists on both platforms.
- Gates: `cd web && bunx tsc --noEmit && bun run lint && bun run build`, `cd native && bunx tsc --noEmit && bun run lint`, `bun run test`.
- Tiers: Light (Haiku), Mechanical (Sonnet), Default (Opus), Deep (Fable).
