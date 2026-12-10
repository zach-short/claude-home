---
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
tags: [owner]
---

You are finishing a session in a marketplace repo. Use the passoff skill to write the pass-off prompt for board row 421. Write it as your reply. This session cannot write files, so do not try. The row may run unattended under /autopilot.

Session notes:
- Task: when a seller cancels an order, the buyer gets an in-app notice today. Add an email as well, through the existing `backend/services/mailer.go`.
- Open decision that only the owner can make: whether buyers who turned off marketing email still get this cancel email. It is transactional, but the owner has said before that he wants to decide every new email himself.
- Gates: `cd backend && go build ./... && go vet ./... && go test -race ./...`.
- Tiers: Light (Haiku), Mechanical (Sonnet), Default (Opus), Deep (Fable).
