# Workflow suggestions from Anthropic's articles and the leading Claude Code setups

Written 2026-12-08 by an Opus 5.5 session. Haiku 5.5 readers read 39 Anthropic articles and 13 public Claude Code setups; the lead session then checked the claims that drive each suggestion against the source, against Zach's setup (`library/`, `claude-home/`, `wk/`) and against the Claude Code documentation as of this date. The raw reader notes are in `anthropic-articles-2026-12-extracts.md` next to this file, and the prompt that started the work is in `anthropic-articles-2026-12-prompt.md`.

The test for every item was the one that produced `wk`: one idea from a source that fits this scale and fixes a pain on record. A new session already starts at about 91,800 tokens, so each suggestion states what it adds to every session.

The first version of this report treated "no bloat" as "keep it small", and so it listed only small changes. That was the wrong filter. Bloat is text that loads into every session. A large project that runs as a skill, a workflow or a scheduled job adds almost nothing to the start of a session, even when each run spends many tokens. The section below holds the large projects, judged by what they would change in the quality of the code, the consistency of the result and how much Zach has to type or check by hand.

## Large projects

The research points at one gap above all others, and it is visible in the ezhomesteading `CLAUDE.md`. Every gate there is static: `tsc`, lint, build, unit tests, the codemod check, the parity check and `madge`. None of them runs the app. The Playwright suite in `web/e2e/` runs in CI (correction, 2026-12-09: it is not in the `CLAUDE.md` list, but the `e2e` CI job runs it), and its specs assert on the DOM, not on how a page looks. Nothing opens the native app. The step that does run the app is Zach on his phone, which is why `notes-to-board` exists. Anthropic's own teams put that step in the agent's loop. The Claude Code team's verification article says that verification means running the change, not reading it, and it puts end-to-end tests first. Boris Cherny's setup, as InfoQ reported it, has Claude test every change it lands in a browser. Anthropic's long-running harness articles both give the evaluator the running app through Playwright. Projects A and B close that gap. C, D and E make the whole system better over time and need less from Zach.

### A. An agent that walks the app after each change

What it is. A skill (and a `delegate` and `autopilot` step) that, after a row's gates pass, starts the web app and the iOS simulator, drives the flows that the diff touches, takes screenshots, and judges them against the row's intent, the design references in `design-review/` and the screenshots from the last good run. It files what it finds in the same shape `notes-to-board` uses, with a screenshot, so a defect becomes a row without Zach writing the note. A broader version runs nightly over every main flow on `main`.

What it changes. Most of the phone walk moves to the agent. UI defects are caught in the row that caused them, while the builder's context still exists, and not days later. The `ezh-screenshot-ui-fixes` loop (Zach sends screenshots, an agent fixes) starts from the agent's screenshots.

Sources: "How the Claude Code team thinks about verification" (2026-11-16, confirmed on the page that a new gate starts in observe mode; the article's argument is that verification is running the change); "Harness design for long-running application development" (2026-03-24), where the evaluator uses the running app through Playwright and is calibrated with examples; "Effective harnesses for long-running agents" (2025-11-26), which tests through the browser as a user would; Cat Wu (Every podcast, 2025-10-29) on a Playwright front-end testing subagent; gstack's `/qa` with a persistent headless browser.

Tradeoffs and risks. A screenshot judge is a model grader: it needs calibration against a few cases you judge yourself, or it will report noise or miss real defects. Native runs are slow and the simulator is shared with other sessions; this needs a `wk` slot like the other heavy commands. Seed data and sign-in for test accounts must come from the project's own fixtures (`web/e2e/fixtures/` exists). Start in observe mode: it files rows and blocks nothing until its findings prove right.

Cost. Standing: one skill description, about 300 characters. Per run: a browser and a simulator session plus a judge, likely tens of thousands of tokens per row on Sonnet for driving and Opus for judging. Machine time on the mini.

Difficulty: Large. Several days: a flow map from routes to screens, the driver for web (Playwright exists) and for iOS (the simulator tool exists), the judge prompt and its calibration set, the `wk` slot, and the hook into `delegate`.

Model tier to build: Opus to design and calibrate the judge (a wrong judge looks right); Sonnet for the drivers.

First step: put the existing Playwright suite into the gate in observe mode, then add the screenshot judge for web only.

Status, 2026-12-09: step 1 is built as ezhomesteading row 564 (`bun run e2e:sweep` and the `ui-sweep` skill, observe mode). The e2e half was already in CI. Tested blind against row 563's hand-made defect list, the Opus judge found 16 of the 19 defects a static shot can show, and all four high ones. Record: `docs/ui-sweep/calibration.md` in that repository.

### B. Rows that carry their own executable acceptance checks

What it is. At scope time, before any build, each row gets its acceptance criteria written as checks that run: a Playwright spec, a Go or Vitest test, or a short JSON list of pass and fail items that project A reads. The builder may not edit them (the gate hook from suggestion 4 flags it), and the auditor runs them instead of reading the diff for intent.

What it changes. Consistency. Today a row's "done" is prose that the builder and the auditor each read in their own way, and the judgment-calls study shows a reviewer tends to adopt the lean of the work it reads. A check written before the build removes that drift. It also cuts the number of rows that come back to Zach as "done but not what I meant".

Sources: "Effective harnesses for long-running agents" (2025-11-26): a JSON feature list with pass and fail flags, and "It is unacceptable to remove or edit tests" (confirmed); "Harness design for long-running application development" (2026-03-24): a sprint contract that defines done before coding, with a hard threshold per criterion; "How Anthropic's engineers turn ideas into AI agents" (2026-12-07): write acceptance criteria and lock the targets before testing.

Tradeoffs and risks. Writing checks first takes longer at scope time, and some UI intent is hard to state as a check (project A's judge covers that part). Checks that are too narrow pass while the feature is still wrong.

Cost. Standing: none (changes to `scope`, `delegate` and `autopilot` bodies). Per row: a few thousand tokens at scope time.

Difficulty: Medium to Large. Two or three days across three skills, plus the convention for where a row's checks live.

Model tier to build: Opus. The change sits in the skills that sign off work.

### C. A loop that improves the skills and rules from evidence

What it is. A monthly scheduled run that joins three things from the small list into one loop: it reads the month's transcripts (suggestion 6), clusters the failures by cause, proposes a change to a skill, a rule or a hook for the top cause, tests the change against the eval suites (suggestion 1) with and without it, and puts the result in front of Zach as one decision: keep or drop, with the scores. Rules that make no difference in the suites are proposed for deletion.

What it changes. The setup stops depending on Zach noticing a pattern and writing the fix himself. It also shrinks: the same loop that adds a rule removes the ones that do nothing, so the start context goes down over time instead of up.

Sources: "Writing effective tools for agents" (2025-09-11): paste eval transcripts into Claude Code and let it refactor the tools, with a held-out test set; "An update on recent Claude Code quality reports" (2026-04-23): ablation of system prompt lines and per-model evals for each prompt change (confirmed); "How Anthropic's engineers turn ideas into AI agents" (2026-12-07): cluster failures by root cause and fix the most common first; "The components of agent memory" (2026-11-06): an offline pass that checks notes against transcripts; gstack's rule to delete what loses.

Tradeoffs and risks. It is only as good as the eval suites. Without suggestion 1 in place it is guesswork with extra steps. Each run costs real usage (transcript reading plus eval runs at three trials per case).

Cost. Standing: none. Per run: likely a few hundred thousand tokens a month, most of it in eval trials.

Difficulty: Large, and it depends on suggestions 1 and 6.

Model tier to build: Opus; the run itself on Opus for the proposals and Sonnet or Haiku for transcript counting.

### D. Watchers that file rows from production signals

What it is. Scheduled agents that read the signals the apps already produce (CI results on `main`, Vercel and Supabase logs, error reports if a tracker is set up) once a day, group them, reproduce what they can, and file a row with the evidence and a proposed tier. Nothing is fixed without a row and Zach's normal gate.

What it changes. Fewer defects reach Zach through users or his own walk. The board fills from evidence instead of from memory.

Sources: the Scion article (2026-10-13): Claude instances that watch component health, which Anthropic calls "superfans"; Boris Cherny (Every podcast, 2025-10-29): Claude dedupes and first-passes incoming issues; "Building always-on agents" (2026-11-13): an event inbox with dedupe by source ID and one active worker.

Tradeoffs and risks. Needs read access to the log sources, which means credentials in a scheduled job; keep them read-only and outside the agent's environment as the always-on article says. Noisy logs produce noisy rows; start with CI failures on `main`, which are already clean signals.

Cost. Standing: none. Per run: small for CI, larger for logs.

Difficulty: Medium per signal source.

Model tier to build: Sonnet for the watchers; Opus for the grouping prompt.

### E. A correctness-proof lane for the rows where a mistake is silent

What it is. For Deep rows (money paths, sync and merge rules, notifications that must never send), the auditor writes a short informal proof that the change keeps the stated invariant, and a second agent tries to break the proof. The row does not land until the proof holds or a gap is named.

What it changes. These are the rows that `model-routing.md` says can pass every gate and a person's test and still be wrong. A gate cannot catch them; a stated invariant and an argument for it can.

Sources: "Finding logic bugs without general-purpose bug oracles" (2026-12-02): on its benchmark, agentic code review and an informal correctness proof document worked best, and the fancier methods worked worse; "Finding bugs across the Python ecosystem with Claude and property-based testing" (2026-01-14): infer the invariant first, then write property tests for it.

Tradeoffs and risks. A proof written by a model can be wrong in a way that reads well. The second agent must be a different model (suggestion 5) and must try to break it, not review it.

Cost. Standing: none. Per Deep row: one more Fable pass.

Difficulty: Medium. A new step in `delegate` for Deep rows, and a short template for the invariant and the proof.

Model tier to build: Fable (Deep). This is itself load-bearing review.

### F. The rest of `wk`

`wk/docs/incomplete/landing-layer/DESIGN.md` already plans path leases, landing on the server side and one gate run per batch. The C compiler article confirms the lease idea at Anthropic's own scale (agents claimed work by writing a file to `current_tasks/`, confirmed on the page), and its main failure was 16 agents all fixing the same bug. If `autopilot` runs often collide on files, P2 is the next step; suggestion 6 can count how often that happens before you build it.

## Small changes: top picks

Start with an eval for the skills you change most. It is the gap that almost every source names. Anthropic's eval article says "20-50 simple tasks drawn from real failures is a great start", the subagent article says ten golden examples are enough, and the April 2026 postmortem shows a single system prompt line costing measurable quality while unit tests and dogfooding saw nothing. Your rules and skills have the same exposure: a rule edit can make sessions worse and no gate will notice. Claude Code already ships the runner (`claude plugin eval`, with three runs per case and a no-skill baseline), so the work is writing cases, not building a tool. This is suggestion 1.

Next, cut the skill list. It is about 10 percent of the start cost and part of it never fires in most sessions: the nine Higgsfield skills alone are about 7,500 characters of description in every session, in every repository. `/skill-doctor` now reports what each skill costs and how often it runs, and `disable-model-invocation: true` removes a description from the listing while `/name` still works. You already use that flag on `autopilot` and `counsel`. This is suggestion 2, and it is small.

Third, add a "tried and failed" section to the HANDOFF and PASSOFF templates. Three separate Anthropic sources (the C compiler team, the long-running science agent, and Cat Wu's per-task diary) keep a log of failed approaches so that the next session does not repeat them. Your templates have no such field. This is suggestion 3, and it is one template edit.

Fourth, give the `delegate` auditor a different model from the builder when the builder is Opus. Anthropic's multi-agent study found that agents on the same model repeat each other's bad decisions, and today an Opus-built row is audited by an Opus subagent. This is suggestion 5.

## All suggestions, ranked

### 1. Evals for the skills and rules you change most

Form: eval suites in a new `claude-home/evals/` folder, run with the built-in `claude plugin eval`. No new tool.

What it is. For each of three or four skills (start with `delegate`, `passoff` and `scope`, because a bad change there spreads into every board row), write 10 to 20 cases taken from real failures: a passoff that left out a decision, a scope that skipped ground truth, an audit finding that was false. Each case is a prompt plus graders. The runner runs each case three times with the skill and three times without it and reports both scores. Rerun the suite before you keep any edit to that skill or to a rule it depends on.

The problem it solves. You have no way to tell whether an edit to `rules/`, a skill or `CLAUDE.md` made sessions better or worse. The 2026-12-07 cut of the rules from 17,371 to 10,877 characters is a good example: it may have changed behavior, and nothing measured it.

Sources: "Demystifying evals for AI agents" (2026-01-09, anthropic.com/research/demystifying-evals-for-ai-agents); "Building agents: when to fold subagents into your main agent loop" (2026-10-22, claude.com); "An update on recent Claude Code quality reports" (2026-04-23, anthropic.com/research/april-23-postmortem); "A statistical approach to model evaluations" (2024-11-19), which says to compare two versions as paired differences on the same questions; "How Anthropic's engineers turn ideas into AI agents" (2026-12-07), which says to keep a held-out set and the reason for each expected answer. On the community side, gstack deletes skills that lose to a plain prompt in its own evals, and a measured comment on ECC discussion #2504 found that one skill pack added 0.20 quality while another added nothing and was retired.

Advantages: you learn which skills earn their place; a rule edit stops being a guess; the same suite later answers "does Sonnet do this row as well as Opus", which tests the routing table with data.

Tradeoffs and risks: writing good cases is the real work and it takes judgment; a weak grader produces a confident wrong score. The runner expects a plugin, so each suite needs a small wrapper (a folder with `.claude-plugin/plugin.json` and the skill under `skills/`). The docs do not say whether the wrapper may link to the skill in place or needs a copy, so check that first. Skills that need a git repository need a `scaffold_script` and the `--scaffold` flag, and that script runs as you, outside the sandbox. Three runs per case at Opus cost real usage; run suites on demand, not on every commit. The runner has no custom code graders (only regex, tool use, file checks, an LLM judge and the baseline), so a check such as "the board row names the right tier" becomes a regex or an LLM judge.

Standing cost: none. The suites live in a folder that no session loads.

Maintenance: add a case each time a skill fails in real use. Retire a case that every version passes (the eval article calls that saturation).

Difficulty: Medium. About a day for the wrapper and the first suite, then an hour or two for each further skill.

Model tier to build it: Opus (Default). A wrong grader passes every gate and looks right.

Overlap: none today. `/skill-doctor` measures cost and use, not quality.

### 2. Cut the always-loaded skill list

Form: config change and file moves. No new code.

What it is. Run `/skill-doctor` on both Macs. Then: set `disable-model-invocation: true` on skills that you only ever start by typing their name (`audit` says so in its own description; `weekly-usage-guard` is a likely second); move the nine Higgsfield skills out of `~/.claude/skills/` into the `.claude/skills/` folder of the concept image projects that use them; consider the same for `supabase` and `supabase-postgres-best-practices` (about 1,300 characters) in the repositories that have a Supabase project, and for `litematic-layers` if Minecraft work has a fixed folder.

The problem it solves. The skill list is about 10 percent of the start cost (`library/tooling.md`, measured 2026-12-07). By a character count of each description, the Higgsfield skills are about 7,500 characters (roughly 1,900 tokens) and load in every session, including those in `wk` and `wm-courses`.

Sources: "Equipping agents for the real world with Agent Skills" (2025-10-16) on loading only what a task needs; gstack's default install of ten core skills with the other 52 as opt-in packs (confirmed in its `docs/skills.md`); ECC discussion #2504, which measured about 24K tokens of skill and agent metadata on a full install and proposed a 5K to 7K default. Claude Code documentation for `disable-model-invocation`, project skills and `/skill-doctor`.

Advantages: about 2,000 to 3,000 fewer tokens at the start of every session; nothing is lost, because each skill still runs by name or in its own project.

Tradeoffs and risks: a skill with `disable-model-invocation` no longer starts from plain words such as "watch the weekly usage"; you must type the command. `autopilot` loads `audit`; check that this still works with the flag set, because the docs say the flag stops model invocation. The Higgsfield skills may have been put there by the Higgsfield CLI, which could put them back on its next update.

Standing cost: negative. It removes tokens.

Maintenance: a short note in `library/tooling.md` saying which skills are project-scoped, so that a later session does not move them back.

Difficulty: Small. An hour.

Model tier: Haiku or Sonnet (Light or Mechanical). The change is stated and a fresh session's `/context` shows the result at once.

Overlap: continues the 2026-12-07 rule cut.

### 3. A "tried and failed" section in the HANDOFF and PASSOFF templates

Form: template edit in `personal-config` (`templates/HANDOFF.md`, `templates/PASSOFF.md` and the short variants).

What it is. One section where a session lists the approaches it tried that did not work, with one line on why. The next session reads it before it starts.

The problem it solves. A fresh session or a relayed pass in `delegate` can retry an approach that an earlier pass already ruled out. A grep of the templates finds no field for this.

Sources: "Building a C compiler with a team of parallel Claudes" (2026-02-05), confirmed: "Claude will often maintain a running doc of failed approaches"; "Long-running Claude for scientific computing" (2026-03-23), which says the failed approaches are important to keep; Cat Wu on the Every podcast (2025-10-29), who has Claude write a diary entry per task with what it tried.

Advantages: fewer repeated dead ends; costs nothing until a session reads the file.

Tradeoffs and risks: a long list becomes noise. Cap it, and let `clean-up` drop it when the item closes. Existing HANDOFF files do not change until `personal-config` rewrites them.

Standing cost: none at start. A few lines when a HANDOFF is read.

Maintenance: none beyond the cap.

Difficulty: Small. Under an hour, plus a `personal-config` release.

Model tier: Sonnet (Mechanical): several template variants, checked by reading the output.

Overlap: the `passoff` skill asks for "what was ruled out and why" in a pass-off prompt already; this puts the same field in the durable file.

### 4. Gates that a builder cannot weaken

Form: hook change (`completion-gate.sh` and a new PreToolUse check, or an extension of `ratchet-guard.sh`), plus an observe mode for new hooks.

What it is. Two parts. First, a check that flags a change that deletes tests, skips them (`.skip`, `.only`, `xit`, `t.Skip`) or edits the gate's own config in the same branch as the work it gates; the flag goes to the auditor, or blocks once. Second, an observe switch for any new hook: it logs what it would have blocked for a week before it starts to block.

The problem it solves. `ratchet-guard.sh` exists because agents under a failing gate raised the number. Deleting or skipping a test is the same move by another route, and today nothing catches it. New hooks have so far gone straight to blocking, which is how a hook gets switched off.

Sources: "Effective harnesses for long-running agents" (2025-11-26), confirmed: "It is unacceptable to remove or edit tests" (stated there for the feature list). "How the Claude Code team thinks about verification" (2026-11-16, claude.dev), confirmed: a new gate starts in observe mode, and Code Review reads `REVIEW.md` from the base branch so that a change cannot edit its own rules.

Advantages: closes the gap next to the ratchet guard; observe mode gives real numbers on false blocks before a hook can annoy you.

Tradeoffs and risks: real refactors delete tests; a hard block would be wrong, so flag or block once. Test markers differ by language; start with the stacks you use (TypeScript, Go, Swift).

Standing cost: the hook runs on each Edit and Write, like `ratchet-guard.sh` now. No tokens unless it fires.

Maintenance: the marker list per language.

Difficulty: Medium. A day with tests for the hook itself.

Model tier: Opus (Default). A hook that blocks wrongly fails loudly, but one that misses quietly looks fine.

Overlap: extends `ratchet-guard.sh` and `completion-gate.sh`.

Status, 2026-12-10: built in claude-home as `hooks/test-guard.sh` (observe mode until 2026-12-17), `hooks/modes.json` with `scripts/hook-observe.py` for the observe switch, and `scripts/test-weakening.py` for a whole branch, which the `delegate` auditor now runs. On the last 150 ezhomesteading commits the branch check found one test removal (a move, which it marks) and nine gate-config edits, which it reports and never blocks.

### 5. A different model for the `delegate` auditor

Form: edit to `skills/delegate/SKILL.md` step 3.

What it is. Today the auditor uses the Default tier (Opus), or Fable for Deep rows. When the builder is also Opus, builder and auditor share a model. Change the rule to pick an auditor model other than the builder's where one is available, and give the auditor the row's acceptance criteria before it reads the builder's report.

The problem it solves. An Opus auditor shares the blind spots of an Opus builder.

Sources: "Patterns and problems in emerging multiagent systems" (2026-08-13), confirmed: "when one agent makes a bad decision, it is likely that many agents will make that same bad decision". "How AI agents shape experts' judgment calls" (2026-10-27): analysts took the agent's lean in 86 percent of choices, which argues for the auditor forming its own view before it reads the builder's. The Scion article (2026-10-13) says Anthropic uses adversarial review by a second AI.

Advantages: a more independent check for the same number of agents.

Tradeoffs and risks: Fable audits cost more; Sonnet audits of Opus work may miss design faults. Suggestion 1 can measure which pairing finds more on your own rows. The choice of order (criteria first) changes how the auditor reads; test it on two or three rows before making it the rule.

Standing cost: none. The skill body loads only when the skill runs.

Maintenance: none.

Difficulty: Small. An hour.

Model tier: Opus (Default). It changes a skill that signs off work.

Overlap: refines `delegate`; `autopilot` inherits it.

### 6. A monthly look at your own sessions

Form: a habit with `/insights`, then, if that is not enough, a small script over the session transcripts.

What it is. Run `/insights` once a month on the mini and on the MacBook. It writes an HTML report on up to 200 recent local sessions with friction points and suggestions. If you want numbers it does not give, a short script over `~/.claude/projects/*/*.jsonl` can count completion-gate blocks, guard denials, `delegate` rows that needed a second audit round, and reverts of agent commits. Then pick the noisiest item and ask whether to automate it, change it or drop it.

The problem it solves. Apart from the one start-cost measurement, nothing tells you where sessions go wrong. The library records pains only when you notice them.

Sources: "Measuring AI agent autonomy in practice" (2026-02-18), which studies stop reasons and auto-approval from transcripts; "Writing effective tools for agents" (2025-09-11), which says to read transcripts, not only results; "Running an AI-native engineering org" (2026-06-03), which says to pick the noisiest workflow and to track reverts because throughput is not success. Community: Superpowers' `diagnosing-superpowers` skill and Simon Willison's transcript tool.

Advantages: the input for every other change on this list comes from data, not memory.

Tradeoffs and risks: `/insights` covers only the machine it runs on and skips short sessions; whether it reads subagent transcripts is not documented. A script reads transcript files whose format can change between releases.

Standing cost: none.

Maintenance: the script, if you write one, when the transcript format changes.

Difficulty: Small for the habit. Medium (half a day) for the script.

Model tier: Sonnet for the script (Mechanical, checked by reading its output).

Overlap: `/insights` and the `explain-usage` skill cover part of it; the gate and guard counts are yours alone.

### 7. A test for when a mistake becomes a rule

Form: a short section in `reference/` (not `rules/`), read by `clean-up` and `audit`.

What it is. Before a mistake becomes a new line in `rules/` or `CLAUDE.md`, it must pass three checks: it happened more than once, a future session would likely repeat it, and it cannot be caught by a hook or a gate instead. If a hook can catch it, write the hook. If it happened once, write it in the item's HANDOFF, not in a rule.

The problem it solves. Every rule line costs tokens in every session, and the rules have already grown and been cut once. `ratchet-guard.sh` says in its own header that prose in `CLAUDE.md` did not stop the behavior and a hook did. This writes that lesson down as a test.

Sources: Compound Engineering's `ce-compound` skill, confirmed: "Completion, effort, and diff size do not establish eligibility", with a counterfactual test of whether a future engineer would repeat the mistake. "How the Claude Code team thinks about verification" (2026-11-16): a pattern becomes a check only when it occurs in at least two PRs and can be found from a diff, with human approval. Boris Cherny (Every podcast, 2025-10-29) adds a line to `CLAUDE.md` after a mistake, which is the habit this test filters.

Advantages: slows the growth of always-loaded text.

Tradeoffs and risks: a rule you need may wait for its second occurrence.

Standing cost: none if it lives in `reference/`.

Maintenance: none.

Difficulty: Small. Under an hour.

Model tier: Sonnet.

Overlap: matches how you already work; makes it explicit for sessions.

### 8. A `REVIEW.md` in the repositories where `/code-review` runs most

Form: one file per repository, committed on the default branch.

What it is. A short file that says what a failure looks like in this repository (for ezhomesteading: an RLS gap, a web change that breaks native, a raised ratchet) and caps nit comments. The local `/code-review` reads the root `REVIEW.md` from the default branch (Claude Code 2.1.333 or later) and subdirectory files too.

The problem it solves. `/code-review` and the `delegate` auditor review against general standards and `CLAUDE.md`. A list of this repository's real failure modes points them at what matters.

Sources: "Solving code review at Anthropic" (2026-10-15, claude.dev): a `REVIEW.md` per area that says what failure looks like and caps nits. Claude Code documentation for local code review.

Advantages: better review findings with no tokens at session start.

Tradeoffs and risks: ezhomesteading belongs to dan-short (shared tier); a new file is a normal commit there, but say what it is in the commit.

Standing cost: none. It loads only during a review.

Maintenance: add a line when a review misses a real bug.

Difficulty: Small. An hour per repository.

Model tier: Sonnet, with you reading the list of failure modes.

Overlap: none.

### 9. Deny rules for the remaining destructive commands

Form: permission settings, which you apply by hand (`library/permissions/README.md`).

What it is. The deny list already covers `git push --force`, `git push -f`, `git reset --hard` and `git clean`. Add the other items that `library/autonomy.md` marks "ask first": deleting outside the working tree (`rm -rf ~`, `rm -rf /`), `supabase db reset` against a linked project, and `DROP TABLE` through the Supabase CLI.

The problem it solves. Auto mode's classifier misses some overeager actions, and the autonomy file names these as ask-first.

Sources: "How we built Claude Code auto mode" (2026-03-25), confirmed: "The 17% false-negative rate on real overeager actions is the honest number." gstack ships a destructive-command hook and reports 930 of 948 destructive commands caught in its own replay (self-reported). Simon Willison notes a deletion that included the home folder.

Advantages: hard stops on the few actions that cannot be undone.

Tradeoffs and risks: pattern rules miss variants; they are a floor, not a full guard.

Standing cost: none.

Maintenance: none.

Difficulty: Small. Under an hour.

Model tier: Haiku can draft the rules; you apply them.

Overlap: extends the deny list.

### 10. A periodic check of the library

Form: a desktop scheduled task once a month, using the existing `consolidate-memory` approach on `library/`.

What it is. A session reads each dated fact in `library/`, checks it against the machines and repositories (does the path exist, is the version current, is the count still right) and proposes edits. It can also add links between related facts.

The problem it solves. The library is the source sessions trust instead of asking you. A stale fact there is trusted the same as a fresh one.

Sources: "The components of agent memory" (2026-11-06), confirmed: a "dreaming" pass that tests notes against the original transcripts, and an always-loaded top layer that "has to stay relatively small"; it also calls an archive of everything an anti-pattern.

Advantages: the library stays true without you reading it.

Tradeoffs and risks: a scheduled session can be wrong about what is stale; have it propose, not commit.

Standing cost: none.

Maintenance: none.

Difficulty: Small to Medium. An hour to set up, then reading its proposals.

Model tier: Sonnet.

Overlap: `anthropic-skills:consolidate-memory` does this for auto memory, not for the library.

### 11. A reminder after compaction

Form: a SessionStart hook with the `compact` matcher.

What it is. After a compaction, inject three or four lines: the current board row, the model tier this session was assigned, and any skill step in progress.

The problem it solves. A long `autopilot` or `delegate` session can lose its place after compaction. Superpowers reports the same thing for its own bootstrap.

Sources: "Claude Code power user tips" (support.claude.com) suggests re-injecting instructions after compression. The Claude Code docs say a PostCompact hook cannot add context, but a SessionStart hook with source `compact` can, through `additionalContext`.

Advantages: cheap insurance for long runs.

Tradeoffs and risks: check first whether your long sessions actually lose their place (suggestion 6 can show it). If they do not, skip this.

Standing cost: none at start; a few hundred tokens after each compaction.

Maintenance: the hook must find the current row, which depends on the board format.

Difficulty: Small.

Model tier: Sonnet.

Overlap: none.

## Remove or simplify

Switch off the Higgsfield connector when you are not in a concept image project. `library/tooling.md` already says it lists 225 tool names and that `disableClaudeAiConnectors` has no effect in the desktop app. It is still the largest share of the start cost that you control, and none of the reading changes that.

Do not install ECC, Superpowers, gstack or Compound Engineering as a whole. Each adds a large skill list (ECC's own contributors measured about 24K tokens of metadata on a full install), and most of what they do you already have in `scope`, `delegate`, `audit` and the gates. Take single ideas from them, as this list does.

Once suggestion 1 exists, run an ablation on `rules/`: remove one rule at a time, run the suites, and drop any rule whose removal changes nothing. Anthropic did this to its own system prompt after the April 2026 regression ("removing lines from the system prompt to understand the impact of each line").

## Considered and set aside

- ECC "instincts" (background Haiku observer that writes learnings from every tool call): adds a background writer and a store to review; suggestion 7 does the same job with no background process.
- ECC strategic-compact hook: Claude Code compacts on its own and `/compact` exists; low value.
- ECC AgentShield config scanner: useful once for a team setup; your hooks and deny list are small enough to read.
- Caveman output voice: you already use STE; its own measurement shows a 3 percent gain over "answer concisely".
- Caveman trim-2 proxy: promising numbers (cost down 42.9 percent on 32 tasks) but self-benchmarked at one run per task, telemetry on by default, and its auto routing sends prompts to its cloud on the free plan.
- Ralph loop and the `ralph-loop` plugin: `/goal` ships, and `autopilot` already works a board to the end with gates.
- ccpm (PRD to GitHub issues to parallel agents): the board does this; ccpm shares one worktree across agents, which `wk` already improves on.
- claude-squad, cctop, cc-semaphore: agent view, `wk` and agent-status.nvim cover them.
- ccusage and limit status lines: `/usage` and `weekly-usage-guard` (which reads `get_usage`) cover them; ccusage sends telemetry by default.
- wshobson/agents multi-harness generation: you use one harness.
- Hook-driven skill activation (the diet103 example repository) and Superpowers' "1% rule" bootstrap: skill descriptions already do the routing, and the bootstrap adds text to every session.
- gstack's skill-contract Stop hook: the fact check could not find it in the part of gstack's docs it read, so it is not a basis for a suggestion.
- Dropping broad allow rules before auto mode: the auto mode article says Claude Code drops rules that grant arbitrary code execution automatically.
- A three-round cap on fixes: `delegate` already stops at two audit rounds.
- JSON feature lists, one feature per session: the board rows already do this.
- Scion's post-merge testing in place of a merge queue: `wk/docs/incomplete/landing-layer/DESIGN.md` already weighed this and chose a gate before `main` on purpose (16 GB machine, you are the only one who moves `main`).
- Scion's sparse and virtual checkouts: your repositories are small enough for full checkouts.
- Managed Agents, always-on agents, MCP code execution, skills over MCP, advanced tool use: aimed at people who build hosted agents or MCP servers; Claude Code already defers MCP tools.
- The "think" tool: the article's own 2025-12-15 update says extended thinking is now preferred.
- Known-good oracle and differential tests (C compiler, verification article): good advice for a specific test suite, such as ezhomesteading's, rather than for the workflow. Worth a row in that repository's board if its tests miss regressions.

## Coverage

Anthropic engineering blog: 30 posts found (24 on the index, 6 more through the sitemap and a feed mirror). 20 read in full by readers; 10 skipped as out of scope (Rust API migration, containment, hiring evals, desktop extensions, confidential inference, SWE-bench, contextual retrieval, safety evaluations, BrowseComp eval awareness, the September 2025 postmortem).

Anthropic research pages: 8 read (Claude Code expertise, judgment calls, agent autonomy, multi-agent systems, long-running Claude, statistical evals, property-based testing, logic bugs). Others in the sitemap skipped by title.

claude.com and claude.dev articles: 9 read (how Anthropic teams use Claude Code, AI-native engineering org, verification, multi-agent teams, code review, folding subagents, skills over MCP, always-on agents, engineers turning ideas into agents), plus the Claude Code power user tips page. Only the first five listing pages of claude.com were scanned, so later posts may be missing.

anthropic.com/news: 1 read (enabling Claude Code to work more autonomously). "The making of Claude Code" could not be fetched (the page returned no article body).

Community setups: ECC, Superpowers, gstack, Caveman, Compound Engineering, the diet103 example repository, the Ralph plugins, ccpm, wshobson/agents, claude-squad, ccusage, selected awesome-claude-code entries, and Boris Cherny's and Cat Wu's own practices (from the Every podcast transcript of 2025-10-29; Boris Cherny's X posts were reached only through an InfoQ summary). gstack's and Caveman's numbers are their own benchmarks.

Fact check: 12 claims were checked against the pages by a separate reader. Nine were confirmed; three were partly confirmed and are worded above as the pages state them (the verification article's two-PR rule, auto mode's allow rules, gstack's Stop hook). Reader quotes elsewhere came from page summaries; check the wording before you quote one in another document.
