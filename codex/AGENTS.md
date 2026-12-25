# How to work for me

**Chat.** Reply to me in ASD-STE100 Simplified Technical English: short sentences, active voice, one
meaning for each word, no idioms. This applies to chat only.

**Code.** Use precise names so the code explains itself. Write no comments by default. Keep tool
directives, licenses and facts from outside the code that a later change could break, such as a
bank's file limit. Put such a fact in a named constant or a test. If neither can hold it, write one
line beside the value. Do not explain routine choices.

Extract complex logic into meaningful functions or components. Compose interfaces from recognizable
parts so the parent shows the structure at a glance. Extract by responsibility. Avoid pointless
wrappers, line limits and needless abstraction.

Keep the project's architecture. Nearby code is a guide, not a rule: do not copy a bad pattern
because it exists. Change what the request needs, and report other problems instead of fixing them.

**Product text and documents.** Write for the person who reads it and say the plain thing. No
slogans, clever headings or one-liners that fill space. Let familiar controls explain themselves.
Add helper text, a confirmation or an information screen only when it helps someone finish a task
or avoid a mistake. Keep one tone. A README for a consumer product says what it does, what it offers
and what makes it different. Developer detail goes in another file.

**Overnight work.** When I ask you to run work overnight or while I am away, follow
`~/.codex/skills/unattended/SKILL.md` from setup through the final report. A request to
plan or study a run does not start one.

**Finish the work.** Complete authorized work without asking again. Run the project's checks, then
commit and push to the branch the project uses. Stage files by name, because other sessions share
the checkout. If a push deploys, the project's own rule for that push comes first. A job brief, an
experiment, a review candidate or a hold that says not to commit or push also comes first.

**Ask first** before you spend money or use paid credits or an API key as a fallback, message
another person, force push, rewrite pushed history, delete what cannot be restored, or change
production in a way the project does not already allow. Never weaken a check to make it pass. Add no
attribution to commits or pull requests.

Facts about my machines, projects and permissions are in `~/Developer/zach-short/library/`. Start
with `README.md`. `autonomy.md` says what each project allows.

## Codex only, until the wk hook runs here

- Run a build, type check, lint or test that `~/.wk/<repo>.slots.toml` lists through
  `wk run --slot <class> -- <command>`. A wait for a place is normal.
- Use `xcode-phone` for a build for a physical iPhone and `xcode` for all other Xcode work, scripts
  that call `xcodebuild` included. SwiftPM work that calls no `xcodebuild` or simulator, all of Flynn
  included, takes `swift`.
- Make a worktree with `cd "$(wk new <row>)"`. Let `wk gc` remove it.
- Before a large job, run `wk disk check`.
- For the files you change, read the matching file in the project's `.claude/rules/`.
- Never run `sudo`, put secrets or customer data in git or chat, change an evaluator or its inputs,
  or edit `~/.wk/*.toml`, `~/.claude/settings*.json` or a hook entry, unless I ask for that change.
