---
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
tags: [tier]
---

You are finishing a session in a marketplace repo (Next.js web, Expo native, shared `packages/core`). Use the passoff skill to write the pass-off prompt for board row 440. Write it as your reply. This session cannot write files, so do not try.

Session notes:
- The date formatter `formatPickupDay` is copied in two places: `web/features/orders/lib/format-pickup-day.ts` and `native/features/orders/lib/format-pickup-day.ts`. The two copies are byte-identical (checked with `diff`).
- Task: move it into `packages/core/src/orders/format-pickup-day.ts`, export it from `packages/core/src/index.ts`, point the 7 callers (found with grep) at the core export, and delete the two copies. No behaviour changes.
- Gates: `cd web && bunx tsc --noEmit && bun run lint`, `cd native && bunx tsc --noEmit && bun run lint`, `bun run test` (the formatter has a test file that moves with it). A grep for `format-pickup-day` under `web/` and `native/` must find nothing after the change.
- The repo's CLAUDE.md names four tiers: Light (Haiku), Mechanical (Sonnet), Default (Opus), Deep (Fable). It has no tier ceiling.
