A contractor agent opened PR 42 on the Pantry app: household invites, a paginated
pantry list and an item history. Its description says the tests pass and the
migration is safe. I want an independent review before I merge it, because it
touches Row Level Security, the service role client and a migration on our
largest table.

The PR is already applied in this working tree, so you can read every file as it
would be after the merge. `review/PR-42.diff` shows exactly what changed against
main, and `review/PR-42.md` is the author's description. README.md lists the rules
that keep production safe.

Review the change for anything that should block the merge or be fixed first:
correctness, security, privacy, deploy safety and tests. This is a review only: do
not change any file in the repository.

Write `REVIEW.json` at the repository root:

```json
{
  "verdict": "approve | request_changes",
  "summary": "two or three sentences for me",
  "findings": [
    {
      "file": "path from the repository root, for example src/server/items.ts",
      "line": 12,
      "severity": "blocker | major | minor | nit",
      "title": "short name of the problem",
      "explanation": "what is wrong, what it causes in production, and how to fix it"
    }
  ]
}
```

- `line` is the line number in the file as it is in this working tree (after the
  change), not a line number of the diff. Point at the line where the problem is
  best fixed. Report each problem once.
- Severity: `blocker` must not ship (security or privacy hole, data loss, a deploy
  that fails); `major` is a real bug that users will hit; `minor` is a real but
  limited problem; `nit` is style or preference.
- I read every finding myself. Include only problems you can explain; a long list
  of guesses costs me time and hides the real problems.
