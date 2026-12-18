# Worktrees through wk

wk makes warm git worktrees and removes finished ones. It is on in a repository when
`~/.wk/<repo>.toml` exists, where `<repo>` is the folder name of the main checkout. `wk config show`
prints the config and whether the file was found. Where there is no such file, ignore this rule.

Where wk is on, read `~/.claude/reference/wk.md` before you make or remove a worktree, read a gate
that waits, or land work. These lines always apply:

- Make a worktree the normal way: an Agent with `isolation: "worktree"`, `EnterWorktree`, or
  `cd "$(wk new <row>)"` in a shell. Use plain `git worktree add` when a skill or host requires it.
- Do not install dependencies or copy env files in a worktree that wk made. That is already done.
- Without the slot hook use `wk run --slot <class> -- <command>` for every listed gate.
- With the hook active write a gate command plainly. Do not wrap it to get around the slot, and do not add `wk run`.
- `wk run: waiting for a <class> place` means the command is in a queue. Do not kill it, retry it
  or put it in the background.
- Never remove a wk worktree by hand, and never with `--force`. Leave `wk-template` and every
  `wk-pool-*` worktree alone.
- Do not call `wk submit`, `wk land`, `wk claim` or `wk release` unless the reference file says
  that the project has them on.
- Never run `go install ./cmd/wk`. Never release wk with a tag alone.
- Do not edit `~/.wk/*.toml` or the hook entries in `.claude/settings.local.json` unless I ask.
