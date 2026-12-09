**Model: Opus 5.5 for the lead session.** The lead must judge each idea against an existing setup, and a wrong call (a duplicate of a built-in feature, a skill that costs context on every session) looks reasonable until it is used. The article readers run on Haiku 5.5, as the owner asked: their job is extraction, and the lead checks their output.

# Mission

Read Anthropic's published articles from 2024 to now, and turn them into a short, ranked list of changes Zach Short can make to his Claude Code workflow. A change can be a new CLI tool, a new skill, a hook, a rule edit, a subagent definition, a config change, or the removal of something that exists. Each suggestion must say in plain terms what it is, what it gives, what it costs, and how hard it is to build.

The end state is one report that Zach reads in one sitting and uses to pick what to build next. This is research and recommendation only. Do not build any suggestion.

A precedent shows the kind of result that is wanted. Anthropic published an article about Scion, an internal system for very large numbers of agent merges (server-side merges, no global lock, sparse workspaces). Zach asked how hard a small personal version would be, and that question became `wk`: a Go CLI that makes warm git worktrees for parallel agents, queues heavy commands into slots, and removes finished worktrees. The value was not a copy of Scion. It was the one idea in the article that fit his scale and his pain. Look for more of those.

# The hard constraint: no bloat

Zach measured his session start cost on 2026-12-07: about 91,800 tokens before the first reply, of which about 10% is the skill list and about 7% was `CLAUDE.md` plus `rules/` (since cut). He works to keep that number small. So:

- Every suggestion must state its standing cost: what it adds to every session (a rule line, a skill description in the skill list, a hook that runs on each tool call) and what it adds only when used.
- Prefer on-demand forms (a skill body, a `reference/` file, a CLI command) over always-loaded forms (a rule, a `CLAUDE.md` line).
- A suggestion that removes, merges or shortens something existing is as valuable as a new one. Look for those on purpose.
- Ten strong suggestions beat forty weak ones. Cut hard.

# Current setup (establish it before you read any article)

Read these first, and build a one-page inventory for yourself. Every suggestion is judged against it.

- `~/Developer/zach-short/library/README.md`, then `me.md`, `tooling.md` and `autonomy.md`. These are facts about Zach, his machines, his tools and how much an agent may do alone.
- `~/Developer/zach-short/claude-home/README.md` and its folders: `rules/`, `reference/`, `skills/`, `agents/`, `hooks/`, `settings.base.json`. This repository is linked into `~/.claude`.
- `~/Developer/zach-short/wk/README.md` and `~/Developer/zach-short/wk/docs/incomplete/landing-layer/DESIGN.md` (the Scion-derived design, phases P1 to P4; only P1 is built).
- The skill list in `~/.claude/skills/` and the `SKILL.md` description line of each of Zach's own skills (audit, autopilot, clean-up, counsel, deep-prompt, delegate, file-layout, land-worktrees, notes-to-board, passoff, scope, weekly-usage-guard, write-doc and others). Read bodies only where a candidate idea overlaps.
- What Claude Code itself now offers. Many ideas from 2024 and 2025 articles are now built in (hooks, skills, plugins, subagents with model choice, worktree isolation, scheduled tasks, background monitors, code review commands, workflow orchestration). Check current Claude Code documentation (use the `claude-code-guide` agent or the docs directly) before you suggest building something. A suggestion to build what already ships is a failure.

Facts about how Zach works, from the library: he gives an agent a goal and expects it to finish; he runs many agents in parallel, mostly on a Mac mini driven from a MacBook; he starts sessions from the Claude desktop app's Code tab; he routes tasks to models by tier (Haiku for stated changes, Sonnet for mechanical multi-file work, Opus as the default for judgment, Fable for work where a mistake passes every gate silently); he keeps project state in board rows, `HANDOFF.md` and `PASSOFF.md` files written by his `personal-config` tool.

# Sources

Primary, read all in range:

- `https://www.anthropic.com/engineering` (the engineering blog). Example: `https://www.anthropic.com/research/demystifying-evals-for-ai-agents`.
- Claude Code posts on `https://claude.com/blog` and `https://www.anthropic.com/news` (launches, best practices, case studies of how Anthropic teams use Claude Code).

Secondary, read selectively:

- `https://www.anthropic.com/research`: only articles about agents, tool use, evals, long tasks, context, multi-agent work, or reliability of model output. Skip interpretability and policy papers unless the title points to a practice an individual developer can apply.

Range: January 2024 to today. Build the article list from the index pages first, and record the date and URL of each. If a site refuses automated fetches, say so, try the other domain for the same article, and record which articles you could not read. Do not fill a gap from memory.

# Procedure

## Phase 1. Inventory (lead, before anything else)

Build the setup inventory above. Write it to the working folder as `inventory.md` so that you can hand the relevant part to readers. Keep it under 80 lines.

## Phase 2. Article list (lead)

Fetch the index pages. Make one list with title, date, URL and a one-line guess of relevance (high, medium, low). Drop articles that are clearly out of scope (pure policy, hiring, model launch notes with no practice in them). Keep a record of what you dropped and why, in one line each.

## Phase 3. Readers (Haiku 5.5 subagents)

Spawn reader subagents with the model set to Haiku explicitly. Do not let them inherit the lead's model. Give each reader a batch of about four to six articles, so that each reader's context stays small. Readers only read and report: give them no write access to any repository, and tell them so.

Each reader gets: the batch of URLs, a short summary of the inventory (the tools and skills that exist, the no-bloat constraint, the parallel-agent way of work), and this output contract. For each article:

- Title, URL, date.
- Two to four sentences on what the article is about.
- Each practice, technique or tool idea the article describes that a single developer with Claude Code could apply. For each one: what it is in one sentence, where in the article it appears (the section heading), a short quote of under 15 words that anchors it, and whether the article says Anthropic uses it, recommends it, or only mentions it.
- A first guess, marked as a guess, at which idea fits the inventory, and which ideas the inventory already covers.
- "Nothing applicable" is a valid answer for an article. Say it rather than stretch.

Readers must not invent ideas the article does not contain, and must mark their own interpretation separately from what the article says.

Run readers in parallel. If one fails or returns thin output for an article the lead rated high, re-run that article once with a fresh reader or read it yourself.

## Phase 4. Synthesis (lead)

1. Merge the extracts into a list of distinct candidate ideas. Merge ideas that appear in several articles, and keep every source.
2. For each candidate, check it against the inventory and against current Claude Code features. Classify it: already done, already built into Claude Code, partly done (name the gap), or new.
3. For every candidate that survives, go back to the source article yourself and confirm that it says what the reader reported. Haiku extracts are leads, not evidence. Drop or correct any candidate the source does not support.
4. Find the fit. For each surviving candidate, name the specific problem in Zach's workflow it solves, with evidence from the files you read (a pain the library records, a gap in a skill, a step he does by hand). A candidate with no real problem goes to the "considered and set aside" list.
5. Look for consolidation: places where an article's idea would let him merge or delete existing skills, rules or hooks.
6. Challenge pass. For the top candidates, ask: is the simplest form a rule line, a skill, a hook, a CLI, or a change in how he already works with no new artifact at all? Pick the lightest form that works. Ask also whether a different idea from the reading would solve the same problem better.

# Report

Write the report as `~/Developer/zach-short/claude-home/research/anthropic-articles-2026-12.md`. Create the `research/` folder if it does not exist; `scripts/install.sh` does not link it into `~/.claude`, so it adds nothing to session context. Follow the writing style in `~/.claude/reference/writing-style.md` (read it first; among other rules: no em dashes, no contractions, plain words). Use plain terms throughout: Zach wants to read the tradeoffs, not decode them.

Contents, in this order:

1. **Top picks.** Three to five suggestions you recommend most, one paragraph each, and why these first.
2. **All suggestions**, ranked. For each:
   - Name and form (CLI tool, skill, hook, rule edit, subagent, config change, removal).
   - What it is, in two or three plain sentences.
   - The problem it solves in his workflow, with the evidence.
   - Sources: article titles, dates and URLs.
   - Advantages.
   - Tradeoffs and risks, including what could go wrong.
   - Standing cost: tokens or lines added to every session, and what runs on every tool call, if anything. Give an estimate and say how you made it.
   - Maintenance cost: what must be kept up to date and by whom.
   - Difficulty: Small (an hour or two, one file), Medium (a day, a few files, some testing), or Large (several days, a new repository or a design document first). Say what the work involves.
   - Model tier to build it, by his routing rules.
   - Overlap with what exists, and anything it would replace.
3. **Remove or simplify.** Things the reading suggests he can cut or merge, with the same fields where they apply.
4. **Considered and set aside.** One line each: the idea, the source, and why not (already built in, no matching problem, too heavy for one person, and so on).
5. **Coverage.** Articles read, articles skipped and why, articles that could not be fetched.

No numeric scores. A ranking with a reason is clearer.

Also save the raw reader extracts as `~/Developer/zach-short/claude-home/research/anthropic-articles-2026-12-extracts.md`, so that a later session can check a claim without reading the articles again.

Commit the two files in `claude-home` and push, per Zach's standing rule on commits. Do not add any attribution trailer to the commit.

# Boundaries and stop conditions

- Do not create, edit or delete any skill, rule, hook, agent, setting or tool. The only files you write are the report, the extracts and your scratch files.
- Do not install anything.
- Fetch public pages only. Do not sign in anywhere.
- If more than a third of the high-relevance articles cannot be fetched, stop after Phase 2 and report which ones and why, before you spend reader runs.
- If the article list in range is much larger than about 80 articles after filtering, keep going, but tell Zach the count in the report and say how you prioritized.
- The task may take a long time. That is expected. Do not shorten the reading to finish sooner. Do shorten the report: length there is a cost to Zach.

# Failure modes to avoid

- A long list of generic advice ("write good tests", "use subagents") with no link to a problem in his setup.
- Suggestions that rebuild a feature Claude Code already ships.
- Trusting a Haiku extract without checking the source.
- New always-loaded rules or skills when an on-demand form would work.
- Novelty for its own sake. A suggestion earns its place by solving a problem he has.
- Copying long passages from the articles. Quote under 15 words, once per idea at most, and paraphrase the rest.

# Done when

The report exists at the path above, each suggestion has every field filled, each claim about an article was checked against the article by the lead, each suggestion was checked against the inventory and current Claude Code features, and the coverage section accounts for every article in range.
