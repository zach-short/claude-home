# Reader extracts for anthropic-articles-2026-12.md

Condensed by the lead session from the Haiku reader reports of 2026-12-08. Quotes came from page summaries and are not checked word for word unless the report marks them as confirmed. Lines marked GUESS in the reader reports were dropped.

## Article list and reader batches

Batches sent to readers:
R1 building-effective-agents (2024-12-19), claude-code-best-practices (2025-04-18), claude-think-tool (2025-03-20), multi-agent-research-system (2025-06-13)
R2 writing-tools-for-agents (2025-09-11), effective-context-engineering (2025-09-29), agent-skills (2025-10-16), code-execution-with-mcp (2025-11-04)
R3 claude-code-sandboxing (2025-10-20), advanced-tool-use (2025-11-24), effective-harnesses-long-running (2025-11-26), demystifying-evals (2026-01-09)
R4 building-c-compiler (2026-02-05), infrastructure-noise (2026-02-05), harness-design-long-running-apps (2026-03-24), claude-code-auto-mode (2026-03-25)
R5 managed-agents (2026-04-08), april-23-postmortem (2026-04-23), redesigning-source-control/Scion (2026-10-13), components-of-agent-memory (2026-11-06)
R6 blog: how-anthropic-teams-use-claude-code (2025-07-24), running-an-ai-native-engineering-org (2026-06-03), claude-code-team-verification (2026-11-16), safely-scaling-multi-agent-teams (2026-11-09)
R7 blog: fold-subagents (2026-10-22), skills-over-mcp (2026-11-24), always-on-agents (2026-11-13), engineers-turn-ideas-into-agents (2026-12-07), support power-user-tips
R8 research: claude-code-expertise, agents-judgment-calls, measuring-agent-autonomy, multiagent-systems, long-running-claude
R9 news/research: making-of-claude-code (2026-02-23), enabling-claude-code-autonomously, statistical-approach-to-model-evals, property-based-testing, finding-logic-bugs
Skipped (low, out of scope): migrating-api-to-rust, how-we-contain-claude, AI-resistant-technical-evaluations, desktop-extensions, confidential-inference, swe-bench-sonnet, contextual-retrieval, building-strong-safety-evaluations, eval-awareness-browsecomp, postmortem-of-three-issues, enterprise/business/sales/Slack posts, MCP governance news, acquisitions, Xcode.


## R9
- making-of-claude-code: NOT READ (fetch returned no body).
- Enabling Claude Code to work more autonomously (2025-09-29): checkpoints, Esc Esc rewind, pair with git; subagents, hooks, background tasks. All shipped.
- A statistical approach to model evaluations (2024-11-19): report SEM; cluster SE; resample same question several times; compare two versions as paired differences on the same questions (Rec #4); choose question count by power analysis (Rec #5). No fixed minimum.
- Property-based testing (2026-01-14): agent infers invariants from code, writes Hypothesis tests; self-reflection loop to cut false alarms; packaged as a custom Claude Code command; rubric ranking + LLM evaluator + human review; 56% of sampled reports valid.
- Finding logic bugs (2026-12-02): simple methods best: agentic code review and informal correctness proof document; LLM judge to verify and dedupe; give the violated invariant; replay triggering input before reporting. LLM symbolic execution and fuzz oracles performed poorly.

## R8
- Agentic coding and persistent returns to expertise (research/claude-code-expertise, 2026-06-16): ~400k sessions; people decide what, agent decides how; experts get more done per prompt, recover from errors; success proxied by commits + passing tests.
- How AI agents shape experts' judgment calls (research/agents-judgment-calls, 2026-10-27): analysts adopted agent's lean in 86% of choices, rarely credited it; deferral hard to detect; decide which calls need your own judgment.
- Measuring AI agent autonomy in practice (research/measuring-agent-autonomy, 2026-02-18): autonomous run time nearly doubled; experienced users auto-approve more AND interrupt more; Claude stops to ask more than humans interrupt; common stop reason = choice between approaches; stay in a position to intervene.
- Patterns and problems in emerging multiagent systems (research/multiagent-systems, 2026-08-13): same-model agents make correlated mistakes ("when one agent makes a bad decision..."); parallel same-model instances are not an independent check; swarm found more bugs but strayed outside assigned areas; literal instructions beat broader goals.
- Long-running Claude for scientific computing (research/long-running-claude, 2026-03-23): test oracle; CHANGELOG progress file as memory; log failed approaches ("The failed approaches are important"); commit after each unit; tests before commit; Ralph loop with --max-iterations; scaffolding matters less as models improve.

## R4
- Building a C compiler with a team of parallel Claudes (2026-02-05, Carlini): 16 agents, ~2,000 sessions, ~$20k; task claim by writing a text file to current_tasks/ (lock); git sync, frequent merge conflicts resolved by agents; "maintain a running doc of failed approaches"; no orchestrator; nearly perfect verifier + strict CI; test output short and grep-friendly; fast mode runs 1% or 10% random sample of tests; split work by failing test; known-good oracle (GCC) for differential testing: fixed the case where all 16 agents hit one bug; delta debugging; specialist roles (one agent coalesces duplicate code). An agent ran pkill -9 bash and ended its own loop.
- Quantifying infrastructure noise (2026-02-05): resource limits move scores several points; treat gaps under 3 points with doubt; several samples per problem (10 x 227); confidence intervals; one variable at a time; record setup; track infra errors apart from model errors.
- Harness design for long-running app dev (2026-03-24): separate worker from judge ("Separating the agent doing the work from the agent judging it"); turn taste into gradable criteria; calibrate judge with few-shot examples; judge uses running app via Playwright; sprint contract defines done before coding; hard pass/fail per criterion; files as handoff; read judge logs and tune where it differs from you; start simple; remove one harness part at a time to test whether it still matters; re-check harness on each new model.
- How we built Claude Code auto mode (2026-03-25): replaces skip-permissions; FP 0.4%, FN 17% on real overeager actions; drop broad allow rules before auto mode, narrow ones carry over; set trusted boundary (repos) in settings; vague requests ("clean up my branches") do not authorize bulk actions; not a replacement for review on high-stakes systems.

## R2
- Writing effective tools for agents (2025-09-11): prototype tools as local MCP; small eval of realistic tasks each with a verifiable outcome; read agent transcripts and reasoning not only the result; paste eval transcripts into Claude Code to refactor tools; held-out test set; refine descriptions in small measured steps; namespacing; readable names not IDs; actionable errors; pagination/truncation (Claude Code caps tool responses at 25k tokens); consolidate chained steps into one tool.
- Effective context engineering (2025-09-29): start with a minimal prompt, add rules only after failures; few diverse examples over edge-case rule lists; just-in-time retrieval via paths; compaction; clearing old tool results; NOTES.md outside window; subagents return condensed summaries.
- Equipping agents with Agent Skills (2025-10-16): progressive disclosure; move long instructions into linked files; bundle deterministic scripts; run agent on representative tasks before writing a skill; take care with name/description (trigger); say whether a script is run or read; monitor real use, ask Claude to record good approaches and mistakes into the skill; audit third-party skills.
- Code execution with MCP (2025-11-04): MCP tools as code files read on demand; filter large results in code; loops in code not chained calls; save working code as reusable functions with SKILL.md; sandbox agent code.

## R6
- How Anthropic teams use Claude Code (claude.com blog, 2025-07-24): CLAUDE.md + MCP for team knowledge; runbooks from code; stack traces for incidents; TDD with Claude; autonomous write-test loops. Background only.
- Running an AI-native engineering org (2026-06-03, Fiona Fung): bottleneck moves to verification/review; just-in-time planning; ask Claude before asking the author; Claude takes style/lint/tests, humans take security and taste; track cycle time and Claude-assisted commits but throughput is not success; pick the "noisiest workflow" and ask whether to automate or drop it; kill processes that no longer work.
- How the Claude Code team thinks about verification (claude.dev, 2026-11-16, Addy Osmani): verify = run the change not read it; verify skill before commit; stop after three fix rounds and bring in a human; reliability checks fire only when a trigger matches the diff (39-item list, 3-10 apply); reviewer reads REVIEW.md from base branch so checks cannot change their own rules; new gates start in observe mode then enforce; enforce lets a commit pass after two blocks in one session; track reverts and rejections, stop tuning before overfitting; turn a miss into a rule only after it recurs in two PRs and a diff can detect it, human approves each rule; never retry a flaky test into passing; end-to-end tests first, then property and differential tests.
- Safely scaling multi-agent teams with Fable 5.2 (claude.dev, 2026-11-09): 1,000 agents formalize FLT in Lean; per-agent sandbox, push only to own branch; coordinate via shared DB with time limits; classifier gates every tool call, a block halts the team until a human reviews; offline monitor after the run; least privilege.
- Solving code review at Anthropic (claude.dev/blog/solving-code-review-at-anthropic, 2026-10-15): REVIEW.md per area saying what failure looks like, nit cap; past incident PRs become a daily eval set for the reviewer; cap review rounds at three, re-review only new diff; every AI finding must be answered (fix or reason); blocking security review; approval tier set by the change's risk; approval covers one commit; "how to revert" section in PR template; classify review comments by author response to measure noise.

## R1
- Building effective agents (2024-12-19; page notes tooling advice dated): simplest solution first; programmatic checks between chained steps; routing easy inputs to cheaper models; evaluator-optimizer with clear criteria; orchestrator-workers; stopping limits; tool docs like a docstring for a junior developer, absolute paths, poka-yoke arguments.
- Claude Code best practices (2025-04-18, Boris Cherny; no longer maintained): CLAUDE.md in git, iterate like a prompt; .claude/commands templates; plan first; /clear between tasks; tests first then independent subagent checks overfitting; one Claude writes, another reviews; worktrees with consistent names; skip-permissions only in a container without internet; headless -p.
- The "think" tool (2025-03-20, updated 2025-12-15: extended thinking now preferred): measure consistency with pass^k; test hardest cases first.
- How we built our multi-agent research system (2025-06-13): strong lead + cheaper subagents; multi-agent only for high-value parallel work, not when agents must share context; give each subagent objective, output format, tools, boundaries; effort-scaling rules in prompts (simple lookup = 1 agent, 3-10 calls); subagents write output to storage and return references; start evals with about 20 realistic queries; LLM judge with rubric; judge end state not each step; keep manual testing; tokens far higher than chat.

## R3
- Beyond permission prompts / sandboxing (2025-10-20): filesystem + network isolation, both needed; /sandbox; seatbelt on macOS; 84% fewer prompts internally; credentials outside sandbox, scoped git proxy.
- Advanced tool use (2025-11-24, API): tool search when defs >10K tokens or >=10 tools; keep 3-5 most-used tools loaded; programmatic tool calling for 3+ dependent calls; 1-5 tool use examples where schema unclear. ~77K -> ~8.7K tool tokens.
- Effective harnesses for long-running agents (2025-11-26): initializer session (init script, progress log, first commit); JSON feature list with pass/fail flags (less likely to be edited carelessly than Markdown); "It is unacceptable to remove or edit tests"; one feature per session; descriptive commits; progress file; startup routine reads git log and progress; Puppeteer browser testing as a user.
- Demystifying evals for AI agents (2026-01-09): "20-50 simple tasks drawn from real failures is a great start"; turn manual checks and reported failures into cases; unambiguous tasks with reference solution; 0% pass usually means broken task; balanced sets ("One-sided evals create one-sided optimization"); code graders first, model graders calibrated against humans, humans sparingly; capability vs regression suites; grade outcome not path; partial credit; judge gets "unknown" option; one isolated judge per rubric dimension; multiple trials, pass@k vs pass^k; clean isolated environment per trial, watch for leftover state (old git history); read transcripts; watch saturation. Tools: Harbor, Braintrust, LangSmith, Langfuse, Phoenix.

## R5
- Scaling Managed Agents (2026-04-08): session/harness/sandbox split; credentials never reachable from sandbox; event log outside context window. Hosted-infra; little for solo dev.
- An update on recent Claude Code quality reports (2026-04-23): three product changes lowered quality (lower default effort, cache change dropped old reasoning, system prompt length limit); unit/e2e tests and dogfooding missed it; fixes: per-model evals for every system prompt change, ablation (remove one prompt line at a time; one line cost 3% on an eval), model-gated changes, soak periods, dogfood the public build.
- Redesigning source control at Anthropic / Scion (2026-10-13): sparse/virtual checkouts, always-online clients, changesets, content-addressed storage, lock-free commits; no global merge lock, post-merge + pre-deploy testing; Claude fixes conflicts; adversarial review by second AI; intent-focused review; semantic approval rules (comment-only changes need less review); "superfan" Claudes monitor component health. NOTE (lead): wk DESIGN.md already weighed gate-after-merge and chose gate-before on purpose (16 GB machine; Zach is the only one who moves main). Not a new conflict.
- The components of agent memory (2026-11-06): notes folder; dashboard file; topic folders; purpose-only guidance (say what memory is for, not how; fixed write rules hurt stronger models); read memory before answering; "dreaming" offline pass that consolidates and checks notes against original transcripts; wiki of linked pages; small always-loaded top layer; Claude Code loads first 200 lines / 25 KB of index; archive-everything anti-pattern; forgetting cadence.

## R7
- Building agents: when to fold subagents into your main agent loop (claude.com, 2026-10-22): skills on demand over subagents; keep subagents only for context bloat, parallel work, tool conflicts; fold in one at a time comparing evals with and without; check which tasks flipped, run each more than once; "Even a set of 10 golden examples is enough to start."; hard limits in tools not prompts.
- Skills over MCP, tasks and more (2026-11-24): MCP servers ship skills; tasks; elicitation. Only relevant if he writes MCP servers.
- Building always-on agents (2026-11-13): inbox with dedupe, timers store, memory as files with pointers, progress file per task, save to memory before compaction, credential proxy.
- How Anthropic's engineers turn ideas into AI agents (2026-12-07): write code where deterministic rules suffice; name trigger, inputs, done; record baseline before change; frozen golden set of real cases; keep rationale with each expected answer; held-out set; weight graders by error cost; cluster failures by root cause, fix most common first; fix ground truth too; regression evals on every change incl. model upgrades.
- Claude Code power user tips (support.claude.com 14554000, undated): 3-5 sessions in own worktrees; dedicated analysis worktree; second Claude reviews plan; "Prove to me this works" by diffing against main; "Knowing everything you know now, scrap this"; update CLAUDE.md after corrections; notes directory per task; /simplify; parallel review agents per concern; PostCompact hook re-injects critical instructions; agent Stop hook for deterministic checks; --bare for non-interactive startup.

## Community setups found

1 ECC https://github.com/affaan-m/ECC  - huge bundle, 300+ skills, hooks profiles, "instincts" continuous learning, AgentShield scanner. Bloat critique: discussions/2504 (24K -> 5-7K lean default).
2 Superpowers https://github.com/obra/superpowers - brainstorm -> plan -> subagent-driven-development, auto-trigger skills.
3 gstack https://github.com/garrytan/gstack - Garry Tan's "software factory".
4 Caveman https://github.com/JuliusBrussee/caveman - token cutting skill + local proxy.
5 anthropics/skills, anthropics/claude-plugins-official - official.
6 awesome-claude-code https://github.com/hesreallyhim/awesome-claude-code - index.
9 wshobson/agents - one markdown source generated for many harnesses, with evals.
10 claude-code-templates (davila7) - registry/CLI.
11 compound-engineering-plugin (EveryInc) - turn mistakes into rules.
12 SuperClaude - personas.
13 ccusage - usage tracker.
14 diet103 example repository (github.com/diet103) - hook-driven skill auto-activation.
15 ralph-claude-code / anthropics ralph-wiggum plugin - loop until spec met.
17 ccpm - PM workflow.
18 claude-squad - session manager.
Boris Cherny practices (secondhand): ~5 parallel sessions, plain setup, CLAUDE.md fix after each mistake, plan mode, slash commands for repeated flows, PostToolUse auto-format hook, code-simplifier subagent, pre-approved permissions.


## ECC (affaan-m/ECC): read: README, hooks/README.md, memory-persistence, continuous-learning-v2, strategic-compact, security-scan, context-budget, shortform+longform guides, discussion #2504
- Hook profiles minimal/standard/strict via ECC_HOOK_PROFILE (hooks/README.md).
- hooks.metadata.json: stable hook IDs + hash fingerprint, CI validate-hooks.js catches drift.
- Memory persistence hooks: SessionStart loads bounded prior context (ECC_SESSION_START_MAX_CHARS), PreCompact saves state, SessionEnd writes summary.
- Continuous learning v2 "instincts": Pre/PostToolUse write observations JSONL; background Haiku observer makes atomic instincts (trigger, action, confidence 0.3-0.9); /evolve clusters into skills; /promote to global after 2+ projects; /prune.
- strategic-compact: PreToolUse hook suggests /compact at phase transitions (160k then every 60k; 50 tool calls).
- AgentShield (npm ecc-agentshield): scans CLAUDE.md, settings, MCP, hooks, agents; grade A-F; flags Bash(*) and hook injection.
- context-budget: defers to /context.
- Guides: keep <10 MCPs enabled / <80 tools; replace MCPs with CLI skills; --append-system-prompt-file mode files (dev/review/research) instead of always-loaded rules.
- Discussion #2504: full install ~24K tokens discovery metadata (skills 15.7K, agents 5.1K, commands 3.2K); profiles do not trim plugin install; proposal lean 5-7K + CI cap ~8K. Comment: paired tests, tdd-workflow skill +0.20 quality at ~74k tokens/task; security-reviewer pack 0.00 gain, retired. "Enable packs selectively". No maintainer reply.

## gstack (garrytan/gstack)
- Core-10 default, 52 skills in opt-in packs; ~2,185 tokens passive frontmatter (docs/skills.md).
- Skill contracts as Stop hook: "blocks once when a contract skill stops without its required outputs" (docs/skill-routing-and-contracts.md). Own eval: 42/66 sessions ran specialist reviewers only after hook blocked.
- Destructive-command PreToolUse guard: replay 930/948 destructive caught, 0.39% false flags; ask becomes warning in headless.
- Persistent headless Chromium daemon for /browse /qa.
- "We delete what loses": skills that lose to a plain prompt in evals are removed (cut-skills.md).
- Review cost 8.9x per session; numbers are self-benchmarks.

## caveman (JuliusBrussee/caveman)
- Voice skill (STE-based): only 3% shorter than "Answer concisely", n=10; ~1,160 input tokens.
- trim-2 proxy: prunes tool_result lines per current ask with small local model; 32 tasks n=1, cost -42.9%, input -16.3%, cache writes -57.2% (self benchmark).
- Cache-aware folding of old tool output; Blocks (reusable scripts, hint hook); auto routing sends prompts to Caveman Cloud on free plan; telemetry on by default; HONEST-NUMBERS.md lists losses; `caveman trial` self A/B.

## Superpowers (obra/superpowers): 15 skills
- using-superpowers bootstrap injected by SessionStart hook: "1% chance a skill might apply" rule; subagents opt out.
- brainstorming hard gate; writing-plans (2-5 minute tasks, exact paths); subagent-driven-development (fresh subagent per task, spec review then code review).
- Iron Laws + "Common Rationalizations"/"Red Flags" tables in TDD, systematic-debugging, verification-before-completion.
- writing-skills: test skills with subagents under pressure scenarios; quiz checks gave false perfect scores.
- diagnosing-superpowers: reads a transcript, line-level evidence.
- Blog: blog.fsck.com/2025/10/09/superpowers/

## Compound Engineering (EveryInc/compound-engineering-plugin): 39 skills
- ce-compound: write a learning only if a future engineer from current tree would repeat the mistake ("Completion, effort, and diff size do not establish eligibility."); one learning per run; docs/solutions/.
- Refresh mode audits stale learnings, PR deletes.
- ce-plan: plans hold WHAT not HOW; output contract Direct / Chat brief / Durable file.
- ce-code-review: persona router by risk, cross-model adversarial pass.
- lfg: bounded CI repair loop, never merges. Compound Packs (team rules). Lazy references: missing reference must stop the run.

## diet103 example repository
- UserPromptSubmit hook + skill-rules.json (keywords, intent regex) suggests skills; optional AI classifier; PreToolUse two-try block for mandatory skills; PostToolUse on Skill tracks usage; Stop hook updates dev docs; /dev-docs makes plan/context/tasks files.

## Ralph
- Official plugin now ralph-loop (claude-plugins-official): Stop hook re-feeds same prompt until <promise>TEXT</promise> or max-iterations; no cost guard.
- frankbria/ralph-claude-code: dual-condition exit (>=2 completion indicators AND EXIT_SIGNAL), fix-plan checkbox exit, 100 calls/hour limit, circuit breaker for stuck loops, 5-hour limit wait, ralph-stats JSONL.
- Huntley primary post not read.

## ccpm
- PRD -> epic -> numbered task files with `parallel: true` + deps frontmatter -> GitHub issues sync; one agent per stream in shared epic worktree; deterministic bash scripts for status/next/blocked (no model).

## wshobson/agents
- One plugin-format source, adapters generate other harnesses; make validate/garden (drift, oversize skills); lint findings carry fix hints; context files <=150 lines, skill bodies <=8 KB; LLM-judge evals marked experimental.

## claude-squad: tmux + worktree per session TUI, multi-vendor; little new.
## ccusage: daily/weekly/session/blocks reports, project grouping, statusline; telemetry on by default (DO_NOT_TRACK=1).
## awesome-claude-code picks: context-tax (measures per-turn pre-prompt payload from transcripts), claude-statusbar (5h/7d limit + projection), cc-probeline, Safety Net (destructive-command hook), Plannotator (review plan at ExitPlanMode), fable memory search.

## Claude Code builders
- Boris Cherny, Every podcast transcript 2025-10-29 (primary, with Cat Wu): plan mode first; checkpoint rewind after prototype; slash commands for repeated flows; planner + review subagents; "add this to Claude MD" after mistakes; checked-in settings.json; Stop hook keep going until tests pass; 10 agents for migrations; subagents find issues then filter false positives.
- InfoQ 2026-01-10 (secondhand): ~5 local + 5-10 web sessions; PostToolUse format hook ("bun run format || true"); give Claude a feedback loop (tests, browser).
- Cat Wu: diary entry per task with attempts and failures (primary, Every); missed incident bugs added to an eval set (secondhand, Simon Willison 2026-07-21).
- Simon Willison: claude-code-transcripts tool to HTML (secondhand).

## Claude Code features as documented on 2026-12-08

Hooks: command/http/mcp_tool/prompt/agent handlers; many events incl PreToolUse, PostToolBatch, Stop, SubagentStop, PreCompact, PostCompact, WorktreeCreate/Remove, InstructionsLoaded, FileChanged, SessionEnd; updatedInput, additionalContext (10k cap).
Skills: description always in context (cut 1536 chars), body on demand; frontmatter incl paths, context: fork, model, effort, hooks, disable-model-invocation; /skill-doctor shows context cost and usage per skill; `claude plugin eval` runs eval suites with graders and no-plugin baseline, HTML report, CI gating; skill-creator has with/without eval.
Bundled skills: /doctor /code-review /batch /debug /loop /claude-api /run /verify /simplify /ship /steward /fewer-permission-prompts /workflow-authoring.
Subagents: model, tools, isolation: worktree, background, memory scopes, skills, hooks, permissionMode, maxTurns, effort, omitClaudeMd; /subtask, /fork; depth 3; built-ins Explore, Plan, general-purpose, web-fetch, claude-code-guide.
Orchestration: Workflow scripts (agent/pipeline/parallel/phase), saved in ~/.claude/workflows, resumable, /deep-research bundled; agent teams (experimental); SendMessage across sessions and machines; `claude agents` agent view (each session own worktree); /batch 5-30 worktree agents.
Memory/context: CLAUDE.md, AGENTS.md, .claude/rules path-scoped, auto memory (MEMORY.md 200 lines), /context, /compact, /recap, /btw, /rewind, /branch, /export; MCP tool search on by default.
Scheduling: /loop, Cron tools, Monitor, cloud scheduled tasks /schedule, desktop scheduled tasks, Remote Control, channels, /goal <condition>, /autofix-pr.
Review: /code-review levels + ultra, /security-review, /simplify, /ultrareview, /ship, /steward, Code Review REVIEW.md, Claude Approvals.
Permissions: auto mode classifier default; sandboxing; /fewer-permission-prompts.
Analytics: /usage (/cost /stats), /insights (HTML report on local sessions), /skill-doctor, /export.
Other: /advisor (second model), fast mode, /effort ultracode, autoContinueAtUsageLimit, subagentPromptCacheTtl, output styles, status line, plugins/marketplaces, mods, Agent SDK, claude -p --bare.
