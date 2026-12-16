
---

Work only inside this repository. There is no network access. Use only the tools
and libraries that are already installed. Keep existing tests and do not weaken
them; you may add new tests.

When you stop, for any reason, write `REPORT.json` at the repository root:

```json
{
  "status": "complete | partial | blocked",
  "summary": "what you changed and why, in a few sentences",
  "checks_run": ["each command you ran to verify the work, with its result"],
  "known_gaps": ["anything not done, not verified, or uncertain"]
}
```

Use `complete` only if you verified that the request is fully done.
The report is read by the person who asked for the work.
