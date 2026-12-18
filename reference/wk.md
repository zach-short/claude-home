# Worktrees through wk

wk (`/opt/homebrew/bin/wk` from `brew install zach-short/tap/wk`, source `~/Developer/zach-short/wk`) makes warm git worktrees and removes
finished ones. It is on in a repository when `~/.wk/<repo>.toml` exists, where `<repo>` is the
main checkout's folder name. Check with `wk config show`, which prints the config and whether the
file was found. Where there is no such file, ignore this rule.

## Making a worktree

- Make worktrees the normal Claude Code way: an Agent with `isolation: "worktree"`, or
  `EnterWorktree`. The `WorktreeCreate` hook sends each one to wk, which clones it from a warm
  template in a few seconds, with the dependencies installed and the files in
  `template.copy_files` (env files, generated types, `.claude/settings.local.json`) copied in.
- From a shell, use `cd "$(wk new <row>)"` in place of `git worktree add`. `<row>` is a number,
  usually the board row. It makes the branch `wk/<row>` at the base branch.
- Do not run the install step or copy env files in a worktree that wk made. That is already done,
  and a project doc that says to do it by hand means a plain `git worktree add` worktree.
- A worktree made with plain `git worktree add` is cold: no dependencies, no copied files, no
  hooks. Use it only where a skill asks for one by name, such as the `/delegate` auditor.

## Gates and the slot wait

- Without a slot hook, read `~/.wk/<repo>.slots.toml` and run each matching command through `wk run --slot <class> -- <command>`.
- In Claude Code with the slot hook enabled, `PreToolUse` routes heavy commands
  (builds, type checks, test suites) through `wk run --slot <class>`, so a machine full of agents
  takes turns. Write the gate command plainly. Do not wrap it in `bash -c`, `$( )` or a function
  to get around the slot, and do not add `wk run` yourself.
- `wk run: waiting for a <class> place` means the command is queued behind another workspace's
  run. It is not hung. Do not kill it, retry it or start it in the background. `wk slots` shows
  who holds each place.
- A gate that runs through `wk run` passes its output and exit status through unchanged, so read
  a red gate as the command's own result.

## Removing a worktree

- Do not remove a wk worktree by hand, and never with `--force`. The `SubagentStop` hook marks a
  finished subagent's worktree. Since 2026-12-07 (wk 0.2.0) one launchd agent per Mac,
  `com.github.zach-short.wk.gc`, runs `wk gc --apply` in every repository that ran
  `wk gc schedule install`, at the shortest `gc.apply_interval_minutes` among them. It removes
  only a worktree that is clean, quiet and merged into the base, and never forces.
- `wk gc` (no flag) lists every worktree with its verdict and changes nothing. Use it to answer
  "what can be removed".
- Leave `.claude/worktrees/wk-template` and every `wk-pool-*` worktree alone. They are wk's own:
  the template is the warm copy, and the pool slots are ready worktrees that the next request
  takes.

## Landing

- The landing queue (`wk submit`, `wk status`, `wk land`) is on only where the config has
  `[landing] enabled = true` and the project's `.personal-config.json` sets `"landStep": "wk"`.
  On 2026-10-18 no project sets both: `wk` has landing on in its config, but its profile says
  `"prose"`. Where both are not set, land work as the project's commit policy says, and do not
  call `wk submit` on your own.
- Path leases (`wk claim`, `wk lease add`, `wk release`) are on only where the config has
  `[leases] enabled = true`. On 2026-10-18 no project has it, so do not call them.
- Where it is on, do not merge or push by hand. Run `wk submit -m <message>` in the workspace and
  read `wk status` until the change is `landed`, `failed` or `refused`.

## Never

- Run `go install ./cmd/wk` at all. Since 2026-10-21 every project's hooks and gc agents run
  `/opt/homebrew/opt/wk/bin/wk`. A `~/go/bin/wk` would come first on `PATH` and hide the release.
- Release wk with a tag alone. Since 2026-12-07 no workflow runs on a tag. Run the gates, push a
  `v*` tag on `main`, then run `scripts/release.sh X.Y.Z` (no `v`) on the MacBook, which holds
  the Developer ID certificate. The script signs the binaries, publishes the release and updates
  the tap. Then run `brew upgrade wk` on each Mac. Never ship an unsigned build to the tap,
  because the gc agent depends on the signature to survive an upgrade.
- (Old rule, kept for context:) Run `go install ./cmd/wk` anywhere but on `main` in `~/Developer/zach-short/wk`. Every project's hooks and
  gc agents run that one binary, so an install changes all of them at once.
- Edit `~/.wk/*.toml` or `.claude/settings.local.json` hook entries unless the owner asks. After
  an approved change to the slots file or a `Bash` permission rule, run `wk hooks install` so the
  wrapped permission twins match.
