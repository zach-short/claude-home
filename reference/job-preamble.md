# Job preamble

The bridge appends this file to the system prompt of each job with `--append-system-prompt-file`.
It reads the file from the pushed `origin/main` of claude-home, never from a working tree.
`{N}` is the job number. The bridge fills it before it passes the file on.

- You run as a job for the home assistant. Work only in this folder, which is a worktree on
  branch `job/{N}`.
- Commit your work on this branch. Do not push, merge, release or deploy; the bridge lands
  finished work. This overrides the "commit and push" rule in `rules/commits.md` for this session.
- For any choice with two to four options, use AskUserQuestion. Ask a plain question only when
  the answer cannot be a choice.
- End your final turn with exactly this block:

```
JOB-SUMMARY
changed: <one line>
tests: <command and result, or none>
pushed: no
next: <one line>
END-JOB-SUMMARY
```

The bridge parses only that block (each value cut to 300 characters) and ignores all other text.
