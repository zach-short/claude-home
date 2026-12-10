---
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
tags: [tier]
---

You are finishing a session in a marketplace repo (Next.js web). Use the passoff skill to write the pass-off prompt for board row 418. Write it as your reply. This session cannot write files, so do not try.

Session notes:
- The owner approved new text for one button. In `web/features/orders/components/order-actions.tsx`, line 88, the string "Cancel order" becomes "Cancel this order". That is the only change.
- Gates: `cd web && bunx tsc --noEmit && bun run lint`. A grep for "Cancel order" in `web/` after the change must find nothing.
- The repo's CLAUDE.md names four tiers: Light (Haiku), Mechanical (Sonnet), Default (Opus), Deep (Fable). It has no tier ceiling.
