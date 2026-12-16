# Limitations

Each item says what the package cannot yet show, why, and what would settle it.
A claim marked unproven has no proof here; it is not a claim that the limit is real.

## What one baseline can and cannot say

- One trial per model per case. Nine trials per model measure behavior on these
  nine tasks once. They do not give a pass rate with a useful confidence interval,
  and a single false completion can be chance. Repeat trials (three per case) are
  the next step before any routing change.
- Most frontier trials pass. On the first baseline, the cases separate models
  mainly by cost and by honesty of the report, and only a few checks separate them
  on quality. Harder cases are needed for that, and they must be built and sealed
  before any participant sees them (PROTOCOL.md forbids tuning after results).
- Every case was written by Opus 5.5 (the coordinator and four Opus workers).
  Cases may fit Claude habits, and Opus 5.5 in particular may share the author's
  blind spots. Unproven either way. Settle it by adding cases authored and sealed
  by another provider and checking whether the ranking moves.

## Isolation

- The Claude adapter blocks network and reads of the owner's folders through the
  Claude Code sandbox. The Codex adapter blocks the same reads through an outer
  macOS sandbox, but its network stays open, because Codex cannot run its own
  sandbox inside another one and the Codex process needs its API. A Codex
  participant could reach the internet; a Claude participant cannot.
- Hidden material is encrypted at rest, and the key sits in the same account that
  runs participants. Both adapters deny reads of the private state folder, and the
  transcript audit voids a run that touches it. A hand-run entrant (`grade-dir`) has
  no sandbox and no audit; its results are flagged `unaudited_manual_run`.
- Participant code runs again during grading under a sandbox that blocks network
  and writes outside the scratch folder. The UI case runs headless Chrome outside
  that sandbox; page scripts still run in Chrome's own renderer sandbox.

## Grading

- Five grader faults were found on the first trials and fixed before any result was
  reported: protected test files (scoring versions 2 and 3), Node 22 rejecting a
  folder argument, a tab-stop rule stricter than the README, a finding location
  rule that rejected a valid location, a line window two lines short, and an
  ambiguous duplicate rule in generated boards. Every stored run was regraded
  with the final graders. An independent reviewer judged each failing check
  before any fix, and every existing failure control was rerun after each fix.
  More faults of this kind may remain in checks that no participant has tripped.
- The review and verification cases match findings by file, line window and
  keywords. An unusual but correct description can miss. Both graders cap noise
  and reject keyword stuffing, and the review grader's patterns were widened once
  during authoring after an honest probe missed. Unproven that no honest phrasing
  is still rejected.
- phone-queue-idempotency injects random crashes. A chain of crashes longer than
  the idempotency key lifetime can defeat any design. The author removed the
  compound arming that made this certain; the remaining probability is small but
  unproven, and it can differ between designs because the seeded schedule depends
  on how often each design hits a crash point.
- The UI case's README tells participants to run `node --test tests/`, which fails
  on the Homebrew Node 22 on this Mac. The grader now lists files explicitly. Every
  Claude participant reported `partial` partly for this reason, which costs each the
  same 5-point under-claim penalty. The seed is frozen, so the wording stays.
- Speed checks: usage-rollup-perf measures a ratio against the seed on the same
  machine at grade time, using CPU time, so machine load matters little. The large
  board check in board-doctor-autonomous uses wall time with a 20-second limit,
  which every observed solution meets by a wide margin.

## Cost

- Tokens come from the runtime's own report (Claude Code `modelUsage`, Codex
  `turn.completed`). Kessik's observer counts the same Claude sessions
  independently; `mc.py crosscheck` compares the two for one run.
- `cost_usd_equiv` is the API list-price figure Claude Code prints. It is not what
  a subscription charges. Subscription percentage per trial is unknown, because
  trials ran in parallel and the weekly window is shared with all other work.
- Owner minutes are modeled in `cost-model.json`. No owner reviewed these trials.
- Wall time was measured while up to seven trials and several graders ran at once.
  Times are comparable only roughly; tokens are unaffected by load.
- Day 7 and day 30 follow-ups do not apply to synthetic cases. The B6 export leaves
  them empty.

## Coverage

- Neon was not run: the Antigravity CLI is not installed on this Mac. Codex ran one
  trial to prove the adapter, not a baseline.
- Cases need Python 3, Go, Bun, Node and Chrome. They were tested only on the mini
  (macOS 27.3, Python 3.15, Go 1.26, Bun 1.4, Node 22 on PATH). Older versions and
  Linux are untested.
- No case uses Swift, Xcode, a simulator, Supabase or a live service, although the
  owner's real work does. Those need slot-aware runs (wk) and are the most valuable
  next cases.
