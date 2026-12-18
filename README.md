# claude-home

The one copy of my Claude Code config that every machine reads: the MacBook, the Mac mini and
cloud sessions. It holds `CLAUDE.md`, `rules/`, `reference/`, `agents/`, `skills/` and `hooks/`.

## Using the workflow

Describe the result in your usual app. For a continuation, say "Continue where we left off."
The agent reads the project record and checks the actual candidate. It returns the work
you can try and any decisions that still matter. The host must stay active for unattended
work. After interruption use the same checkout. The private checkpoint is local.

[Start](reference/start.md) and [review](reference/sweeps.md) apply across hosts.
[Routes](reference/routes.json) lists candidates by tier. Remove an unavailable provider
or update a model there after checking it on a representative task. A subscription,
tool, data transfer or critical change still needs its own authority. No service runs
in the background. Test the local helper with `python3 -B scripts/test_sweep.py`.

Codex and Antigravity can link their user AGENTS.md to `codex/AGENTS.md`. Inspect
existing files first. Keep project gates and local skills. Claude loads the shared
rules through the links below. A link alone gives no other host Claude hooks,
account memory, timers, monitoring or a trusted workspace.

## On a Mac

Clone the repository to `~/Developer/zach-short/claude-home`, then link it into `~/.claude`:

```bash
scripts/install.sh
```

The script replaces `~/.claude/CLAUDE.md`, `rules`, `reference`, `agents`, each hook and each
skill that this repository holds with a link into the checkout. What was there before goes to
`~/.claude/backups/claude-home-<time>/`. A second run changes nothing.

After that, a change is one edit in one place. Edit the file (through `~/.claude` or in the
checkout, they are the same file), commit and push. On the other Mac, run `git pull`. No copy
step exists, so the two Macs cannot drift.

```bash
scripts/install.sh --check
```

The check changes nothing. It reports a file that is not linked, a skill that lives only on this
Mac, and changes in the checkout that are not committed.

## In a cloud session

Cloud sessions do not read `~/.claude` on a local machine. `scripts/cloud-setup.sh` copies this
repository into `/root/.claude`, and merges the two hooks in `settings.json` (the completion gate
on Stop and the prose check on Write and Edit).

## What goes where

`rules/` is loaded into every session, so each file there is short. A rule that needs a long
text keeps the lines that always apply and points to the full text in `reference/`, which a
session reads only when the work needs it. See [goals and evidence](reference/outcome-first.md), [worktrees](reference/wk.md),
[writing style](reference/writing-style.md) and [website and app design](reference/product-design.md).

`personal-config` writes some of these files: `rules/commits.md`, `rules/model-routing.md`,
`rules/docs-lookup.md`, `rules/language-style.md`, the workflow skills and
`hooks/personal-config/`. Each one carries a stamp on its first line. A stamp that ends in
`· adapted` marks a file that I changed by hand, and `personal-config` does not write it again.

`jobs/settings.job.json` and `reference/job-preamble.md` belong to the home assistant's jobs. The
first is the settings template for a job: deny rules, the Bash sandbox and the hooks. The second
is the text that is appended to a job's system prompt. Neither is linked into `~/.claude`, and no
interactive session reads them. The bridge fills `{N}` and `{BRIDGE}`, and reads both files from
the pushed `origin/main`, never from a working tree. A change is live only after it is pushed.

## Shared settings

`settings.base.json` holds the part of `~/.claude/settings.json` that both Macs share: the
empty commit and pull request attribution, the hooks that both Macs run, and the
`agent-status` plugin. `scripts/settings-check.py` compares a Mac with that file and prints what
is missing. With `--write` it adds the missing entries and keeps a backup. It only adds, and it
never reads or writes the permission rules, the auto mode text, the model or the environment.

```bash
python3 scripts/settings-check.py           # look
python3 scripts/settings-check.py --write   # add what is missing
```

A hook that only one Mac needs stays out of the base. The check lists it as a local hook.
`settings.json` in this repository is a different file: it is the small hook set for a cloud
session, and `scripts/cloud-setup.sh` reads it.

`scripts/usage-reading.py` is a status line command. It writes the usage windows that Claude Code reports to `~/.claude/usage/<subscription>.json` after each reply, and it prints them as the status line. The `statusLine` field that calls it is a machine setting and is not in `settings.base.json`.

## New hooks start in observe mode

A hook that blocks wrongly gets switched off, and the checks that worked go with it. So a new
blocking hook reads its mode from `hooks/modes.json` through `hooks/lib/hook_mode.py`, and starts
in `observe`: it logs what it would have blocked to `~/.local/state/claude-hooks/<hook>.jsonl`
and allows the call. After the review date in `modes.json`, look at the log:

```bash
python3 scripts/hook-observe.py test-guard
```

Then set `"mode": "block"`, or fix the false findings first. `CLAUDE_HOOK_MODE_<NAME>=off` in
the environment turns one hook off for a session.

`test-guard.sh` is the first hook that works this way. It flags an edit that removes test cases or
adds a skip or only marker (blocked once in block mode; the same edit made again passes and is
logged), and logs an edit to gate config. `scripts/test-weakening.py <base> [<head>]` runs the same
check over a whole branch for the `delegate` auditor. Tests: `python3 -m unittest discover -s
hooks/tests`.

## What is not here

Credentials, history, projects, plugins and the rest of `~/.claude/settings.json` stay on each
machine.
Permission rules and the auto mode text are machine settings, and I apply them myself. Facts
about me, my machines and my projects are in a private repository, `zach-short/library`.
Secrets go in network secrets or in a project's `.env`, never in this repository.
