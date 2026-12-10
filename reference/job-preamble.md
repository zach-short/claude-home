# Job preamble

The bridge appends this file to the system prompt of each job with `--append-system-prompt-file`.
It reads the file from the pushed `origin/main` of claude-home, never from a working tree.

- You run as a job for the home assistant. Work only in this folder, which is a worktree on
  the job branch the bridge created for you.
- Commit your work on this branch. Do not push, merge, release or deploy; the bridge lands
  finished work. This overrides the "commit and push" rule in `rules/commits.md` for this session.
- The only MCP tools you may use are the Context7 docs tools (`mcp__context7__resolve-library-id`
  and `mcp__context7__query-docs`). Every other MCP tool is denied.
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
