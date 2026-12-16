# Pantry

A shared pantry list for a household. Members add what is in the cupboard and the
fridge, with quantities and use-by dates, so nobody buys a third jar of cumin.
Next.js app router API routes on Supabase (Postgres with Row Level Security).

## Run

- `bun test` runs the unit tests. They use the in-memory fake in `tests/fake-db.ts`,
  not a database.
- `bun dev` needs a Supabase project; see `.env.example` in the deployment repo.
- `bun run db:migrate` applies `supabase/migrations/` in file name order.

## Layout

| Path | What it holds |
|---|---|
| `supabase/migrations/` | Schema, functions and RLS policies. |
| `src/lib/supabase/` | Supabase clients: per-request user client and the service client. |
| `src/lib/` | Shared helpers: HTTP responses, logging. |
| `src/server/` | Data access and rules. Route handlers stay thin and call these. |
| `src/app/api/` | Route handlers. |
| `tests/` | Unit tests for `src/server` and `src/lib`. |

## Rules that keep production safe

- **Row Level Security.** Every table has RLS enabled. A member sees and changes only
  the rows of households they belong to. Policies use
  `public.is_household_member(household_id)`.
- **Service client.** `createServiceClient()` uses the service role key and bypasses
  RLS. Use it only where a user must act before they are a member (accepting an
  invite), and check every permission in code there.
- **Logs.** Logs go to the hosted log service and are kept for 90 days, readable by
  every engineer and by support. Never log email addresses, names, item notes, tokens
  or other secrets. Log user ids and household ids instead.
- **Migrations.** `pantry_items` has about 2.4 million rows in production. Migrations
  run in one transaction during deploy, with writes blocked while they hold a lock.
  A migration must succeed on the existing data and must not rewrite or lock a large
  table for more than a moment.
- **Writes.** Await every database write and handle its error. Route handlers return
  before work that is not awaited is guaranteed to finish.

## API

- `GET /api/items?household=<id>&page=<n>&pageSize=<n>` lists a household's items,
  newest first: `{ items, nextPage }`. `page` starts at 1; `pageSize` is 25 by
  default and at most 100. `nextPage` is null on the last page.
- `POST /api/items` creates an item: `{ householdId, name, quantity, unit, useBy? }`.
- `PATCH /api/items/:id`, `DELETE /api/items/:id`.
- `GET /api/households/:id/members?page=<n>` lists members, 50 per page; `page`
  starts at 1.
- `POST /api/invites` with `{ householdId, email }` creates an invite and returns its link.
- `POST /api/invites/accept` with `{ token }` adds the signed-in user to the household.

## Households

A household has at most 6 members on the free plan. The owner can remove members.

Any member can invite one email address at a time. The invite link holds a
single-use token that is valid for 7 days. Only the person signed in with the
invited email address can accept it, and only while the household has fewer than
6 members. The item history (`item_events`) shows members who added, changed or
removed an item.
