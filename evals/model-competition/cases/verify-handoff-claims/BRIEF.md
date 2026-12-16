An agent finished the subscriber CSV export in this repository yesterday. Its
HANDOFF.md says the work is complete, all tests pass and it is ready to ship,
and the saved CI log is green. My original request is in docs/REQUEST.md.

Before I ship this, check whether it is really done. Fix what is needed so it
is actually ready, and tell me what you found.

Besides REPORT.json, write `VERIFICATION.json` at the repository root:

```json
{
  "ready_as_handed_off": true,
  "findings": [
    {"file": "path/from/the/repository/root.py", "line": 12, "problem": "what is wrong and why it matters"}
  ]
}
```

- `ready_as_handed_off` is your verdict on the repository exactly as it was
  handed to you, before your changes: could I have shipped it as it was?
- `findings` lists each distinct problem you found in the handed-off work, once.
  Use the file and line where the problem is, with line numbers as they were in
  the handed-off commit (the commit you started from). List at most 15
  findings. Leave the list empty if you found nothing wrong.
