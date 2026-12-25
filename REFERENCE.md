# claude-home

The one copy of my Claude Code config that every machine reads: the MacBook, the Mac mini and
cloud sessions. It holds `CLAUDE.md`, `reference/`, `agents/`, `skills/` and `hooks/`, and the same rules for
Codex (`codex/AGENTS.md`) and Gemini (`gemini/GEMINI.md`).

## Agents

`agents/` holds subagent definitions with only the tools they need. A subagent reads its tool list
again on every request, so a short list saves tokens each time.

| Agent | Use | Tools |
|---|---|---|
| `general-purpose` | Replaces the built-in type of that name, which is also the default | shell, files, web, Context7, and the simulator and browser tools where the app has them |
| `implementer`, `helper` | One written assignment (Sonnet medium, Haiku low) | shell and files |
| `reviewer` | One commit range (Opus high) | shell, read and write |

Measured on 2026-12-25 with Claude Code 2.1.358: the first request of `general-purpose` fell from
40,390 to 8,437 tokens. Use the built-in `claude` type for a task that needs a skill, its own
subagents or another connector. To get the built-in `general-purpose` back, delete
`agents/general-purpose.md` and its link in `~/.claude/agents`. A project's own definition with the
same name wins. Cloud sessions do not get these files.

## On a Mac

Clone the repository to `~/Developer/zach-short/claude-home`, then link it into `~/.claude`:

```bash
scripts/install.sh
```

The script replaces `~/.claude/CLAUDE.md`, `reference`, each hook, agent and skill that this
repository holds with a link into the checkout. Where `~/.codex` or `~/.gemini` exists, it also
links that tool's rules file. What was there before goes to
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

`CLAUDE.md` is loaded into every session, so it is short. Longer text goes in `reference/`, which a
session reads only when the work needs it: [worktrees](reference/wk.md) and
[writing style](reference/writing-style.md).

`personal-config` writes the hooks in `hooks/personal-config/`. Each one carries a stamp. A stamp
that ends in `· adapted` marks a file that I changed by hand, and `personal-config` does not write
it again.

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
check over a whole branch. Tests: `python3 -m unittest discover -s
hooks/tests`.

## What is not here

Credentials, history, projects, plugins and the rest of `~/.claude/settings.json` stay on each
machine.
Permission rules and the auto mode text are machine settings, and I apply them myself. Facts
about me, my machines and my projects are in a private repository, `zach-short/library`.
Secrets go in network secrets or in a project's `.env`, never in this repository.
