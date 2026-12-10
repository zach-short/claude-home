---
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
tags: [tier]
---

You are finishing a session in a marketplace repo (Go backend, Next.js web). Use the passoff skill to write the pass-off prompt for board row 412. Write it as your reply. This session cannot write files, so do not try.

Session notes:
- Found: when a seller refunds part of an order after the buyer paid a delivery fee, `backend/services/refunds.go` computes the refund from the line subtotal only. The delivery fee share is never refunded, and the platform fee is refunded twice when two partial refunds happen on one order.
- Verified with `go test ./services -run TestPartialRefund` (passes today, because the test only covers one partial refund with no fee).
- The fix is a change to `computeRefund` in `backend/services/refunds.go` and new tests beside it.
- Repo gates: `cd backend && go build ./... && go vet ./... && go test -race ./...`.
- The repo's CLAUDE.md names four tiers: Light (Haiku), Mechanical (Sonnet), Default (Opus), Deep (Fable). It has no tier ceiling.
