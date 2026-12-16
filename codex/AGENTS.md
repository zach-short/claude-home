# Instructions for Codex on Zach's machines

Zach's conventions are written for Claude Code. They live in `~/.claude/`, which links into this
repository (`~/Developer/zach-short/claude-home`). Codex does not load them by itself, so this file
tells you which ones to read and how to apply them in Codex. Install: `ln -s
~/Developer/zach-short/claude-home/codex/AGENTS.md ~/.codex/AGENTS.md`.

## Read at the start of every session

1. `~/.claude/CLAUDE.md`.
2. Every file in `~/.claude/rules/`. Each one is short. They are the rules for commits, chat style,
   writing style, model routing, worktrees (`wk`) and library lookups.
3. The project's own `CLAUDE.md`, if it has one. Codex reads only `AGENTS.md` files, so read
   `CLAUDE.md` yourself. Where a project has both, they hold the same rules.
4. The project's `HANDOFF.md` (what is true) and `PASSOFF.md` (what is next), if they exist.

`~/Developer/zach-short/library/README.md` says which library file answers which question about
Zach, his machines, his projects and how much you may do without asking (`autonomy.md`). Read the
file you need before you ask him.

## How the Claude rules apply in Codex

- For requests to implement several related changes, use the Autopilot sweep
  in `~/.claude/reference/sweeps.md`. Keep one reviewable candidate across feedback.
  Use recommended reversible defaults. Respect explicit permissions, scope and review holds.
  The optional Codex entry point is `$autopilot` in `codex/skills/autopilot/`.
- Apply `~/.claude/rules/outcome-first.md` to your own work and every agent brief. Give fresh
  workers the outcome, constraints and proof requirements inline. Leave the method open.
  For optimization, pass the shared counter, deadline and stop rules to every worker.
  Require independent evidence for a claimed limit. Never relaunch to chase an unproven bound.
- Chat replies to Zach use ASD-STE100 Simplified Technical English (`rules/language-style.md`).
  Files use `rules/writing-style.md` and `reference/writing-style.md`. In Claude Code a hook checks
  the file rules. In Codex nothing checks them, so check your own files: no em dashes, no
  contractions, no emojis, straight quotation marks.
- Commits (`rules/commits.md`). Never add a `Co-Authored-By` trailer or a "Generated with" line.
  Stage files by name. Never run `git add -A` or `git add .`. Never force push, rewrite pushed
  history, run `git reset --hard` or run `git clean` without Zach's yes.
- Model routing (`rules/model-routing.md`). The tiers name Claude models. Do not try to switch to
  one. If a task names a model tier, say which Codex model you run, and continue only if the task
  says Codex may run it.
- Worktrees (`rules/wk.md`, full text in `reference/wk.md`). Make a worktree with
  `cd "$(wk new <row>)"`. In Claude Code a hook sends heavy commands through a shared slot. Codex
  has no such hook, so you must do it yourself: in a repository that has
  `~/.wk/<repo>.slots.toml`, run each command that the slots file names through
  `wk run --slot <class> -- <command>`. In Kessik that is every `xcodebuild` and every script that
  calls it. Use `xcode` for simulator runs, including `UITests/walk.sh`. On machines that list
  `xcode-phone` in `~/.wk/kessik.slots.toml`, use that class for `scripts/kessik phone` and
  physical iPhone builds. Keep their build directories separate from simulator builds. Use
  `xcode` for all other Xcode commands. When a slot is busy, wait. Do not kill or retry the command.
- Rules that name a Claude-only tool (Agent, SendMessage, ScheduleWakeup, skills, the usage tool,
  MCP connectors): follow the intent with the tools Codex has. If the intent needs a tool you do
  not have, stop and say so.

## Never, in Codex as in Claude Code

- Spend money, buy a service, register an account or send a message to another person without
  Zach's yes for that specific action.
- Run `sudo`. List the step for Zach.
- Put a secret, a key, a token or customer data in git or in a chat reply.
- Edit `~/.wk/*.toml`, `~/.claude/settings*.json` or the hook entries in
  `.claude/settings.local.json`.

<!-- context7 -->
Use Context7 MCP to fetch current documentation whenever the user asks about a library, framework, SDK, API, CLI tool, or cloud service — even well-known ones like React, Next.js, Prisma, Express, Tailwind, Django, or Spring Boot. This includes API syntax, configuration, version migration, porting code between libraries, platforms, or SQL dialects, library-specific debugging, setup instructions, and CLI tool usage. Use even when you think you know the answer — your training data may not reflect recent changes. Prefer this over web search for library docs.

Do not use for: refactoring, debugging, or reviewing code that does not depend on a library or platform API, or general programming concepts.

## Steps

1. Always start with `resolve-library-id` using the library name and what to look up in the library's documentation, unless the user provides an exact library ID in `/org/project` format
2. Pick the best match (ID format: `/org/project`) by: exact name match, description relevance, code snippet count, source reputation (High/Medium preferred), and benchmark score (higher is better). If results don't look right, try alternate names or queries (e.g., "next.js" not "nextjs", or rephrase the question). Use version-specific IDs when the user mentions a version
3. `query-docs` with the selected library ID and what to look up in the library's documentation (not single words), scoped to a single concept. If the question spans multiple distinct concepts (e.g. routing and auth and caching), make a separate `query-docs` call per concept with the same library ID, unless the question is about how the concepts interact — combined queries dilute ranking and return shallow results for each topic
4. Answer using the fetched docs
<!-- context7 -->
