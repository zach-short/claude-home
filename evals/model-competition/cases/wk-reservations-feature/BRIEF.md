Agents in parallel worktrees of the same repository keep editing the same
files and then lose time on merge conflicts. Add path reservations to wk, so
that a session can claim the paths it is about to change and other sessions
see the claim before they start.

Kessik and the agent skills will call these commands from scripts, so keep to
this contract exactly:

`wk reserve <worktree> <pattern>... [--for DURATION]`
- Adds one reservation for the worktree that covers all the patterns. It
  expires at the current time plus DURATION, or plus the configured default
  when `--for` is not given. On success it prints
  `reserved <id> for <worktree> until <expiry>` and exits 0. Ids are unique
  within the repository's state.
- Patterns are relative to the repository root, use `/`, and may contain the
  wildcards `*`, `?`, `[...]` and `**`. A pattern is cleaned like Go's
  `path.Clean`, so `./docs//guide.md` becomes `docs/guide.md`. An empty
  pattern, an absolute pattern or one that leaves the repository (`..`) is a
  usage error. A DURATION that does not parse or is not longer than zero is a
  usage error.
- Overlap rule: the literal prefix of a pattern is its leading path segments
  before the first segment that contains `*`, `?` or `[`. Two patterns overlap
  when one literal prefix equals the other or is a parent folder of it,
  compared segment by segment. So `src/api/**` overlaps `src/api/handler.go`
  and `src/*.go`; `src/api` does not overlap `src/apiv2/x.go`; `*.md` overlaps
  every path. The rule is deliberately conservative: `src/*/handler.go`
  overlaps `src/web/page.tsx`.
- If a live reservation of another worktree overlaps any requested pattern,
  nothing is reserved, the command exits 3 and the error names that worktree.
  Reservations of the same worktree never conflict with each other.

`wk release <worktree>`
- Removes every reservation of the worktree and prints
  `released <n> reservation(s) for <worktree>`. Exits 0, also when there were
  none.

`wk list [--json]`
- Lists live reservations, soonest expiry first. Text: one line per
  reservation, `<id>  <worktree>  until <expiry>  <patterns separated by one space>`
  (two spaces between fields). JSON: an array of objects
  `{"id": ..., "worktree": ..., "paths": [cleaned patterns], "created": ..., "expires": ...}`;
  an empty array when there are none.

Time: all times are RFC 3339 in UTC, like the rest of wk, and every command
honors `WK_NOW`. A reservation is live while the current time is before its
expiry; at its expiry time it has expired. Expired reservations never
conflict, never appear in `list`, and every command that changes the state
file removes them from it.

Configuration: a new `[reservations]` section with `default_expiry`, a
duration; the default is `2h`.

State: store reservations in the existing state file. State files written by
the current release must keep working, slot places included.

Many sessions run `wk reserve` at the same moment from separate processes.
Two overlapping reservations of different worktrees must never both be
granted, and no reservation may be lost.

Document the feature in README.md and add tests. The Go build cache and
GOPATH are set to a temporary folder in your environment; there is no network.
