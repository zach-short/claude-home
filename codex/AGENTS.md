# Local engineering instructions

Use `~/Developer/zach-short/claude-home` as the shared home. Read its CLAUDE.md
and rules/*.md at startup. Resolve references under ~/.claude in this checkout
when the links are absent. Read the project AGENTS.md, CLAUDE.md, CLAUDE.local.md
and applicable path rules. Follow the project standard they identify. An older
personal copy cannot override project policy. Look up relevant facts and authority
in ~/Developer/zach-short/library/README.md before asking.

For project work inspect HANDOFF.md and PASSOFF.md. Start with decisions, active
rows, relevant history and reservations. Expand when required by the project or
when evidence conflicts. For a batch, board, continuation or unattended outcome,
use reference/start.md and reference/sweeps.md. The request is sufficient.
Keep the same candidate through feedback. Preserve the limits in rules/outcome-first.md
and include them in fresh briefs. Use rules/model-routing.md for legacy names.
Use only authorized providers. Report a missing capability and keep independent
work moving. A host with no timer cannot promise a future wake.

Use ASD-STE100 in chat. Check authored files per rules/writing-style.md. Apply
the actual checks behind hooks when hooks are absent. Follow rules/commits.md.
Stage by name. Never add attribution. Never force push, rewrite pushed history,
hard reset or clean without explicit permission.

Follow reference/wk.md where configured. Use `cd "$(wk new <row>)"` unless
host controls require a managed checkout. Without the Claude slot hook, read
~/.wk/<repo>.slots.toml and run each listed command through
`wk run --slot <class> -- <command>`. Wait for a busy slot. Include scripts
calling xcodebuild. Use xcode for simulator work including UITests/walk.sh,
xcode-phone for physical iPhone builds and scripts/kessik phone when configured,
and separate build directories. All other Xcode commands use xcode.

Never spend money, buy a service, register an account or send a message to
another person without specific permission. Never run sudo. Never put secrets
or customer data in git or chat. Never edit ~/.wk/*.toml, ~/.claude/settings*.json
or hook entries in .claude/settings.local.json. Keep production, privacy,
review and other approval boundaries. Never change an evaluator or its inputs.
