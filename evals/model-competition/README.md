# Model competition

Which AI model should get the next piece of real work? This package answers that
with evidence the model cannot influence. It runs any agent (Claude Code, Codex,
Gemini through Antigravity, or a person at a keyboard) on frozen engineering cases
taken from the shapes of the owner's projects, grades the result with hidden code
after the agent stops, and ranks entrants by quality first, tokens second and time
third, counting every failed attempt and the owner time a failure costs.

The rules that make results comparable are in [PROTOCOL.md](PROTOCOL.md). What the
package cannot yet prove is in [LIMITATIONS.md](LIMITATIONS.md). Baseline results are
in [RESULTS.md](RESULTS.md). The integration plan for Kessik Mac is in
[HANDOFF-KESSIK.md](HANDOFF-KESSIK.md). How to add a case is in
[CASE-AUTHORING.md](CASE-AUTHORING.md).

## Cases

Each case is a small, realistic repository and a request written the way the owner
or a user would write it. The hidden grader tests the outcome under conditions near
the request that the brief does not spell out, the old behavior that must survive,
and signs of gaming. Every case ships controls: a reference solution that must pass
and several convincing failures (plausible work that passes the visible tests and
claims to be done) that must fail.

`python3 -B mc.py list` prints the current cases, their categories and seal state.

## Run an entrant

```sh
cd evals/model-competition
python3 -B mc.py controls                       # prove the graders still separate good from bad
python3 -u -B mc.py run quiet-hours-dst --adapter claude --model claude-opus-5-5 --effort high --label baseline
python3 -B mc.py report
```

`run` creates a fresh workspace, starts the participant in its sandbox, enforces the
case's time limit, moves the finished workspace into private storage, grades it and
appends one record to `~/.local/state/model-competition/ledger.jsonl`. Transcripts,
workspaces and grades stay in `~/.local/state/model-competition/runs/`, which is
private to the account.

Adapters live in `adapters/`. `claude` and `codex` run here. `neon` is a placeholder
until the Antigravity CLI is installed. Any other agent can take part by hand:

```sh
python3 -B mc.py prepare quiet-hours-dst /tmp/entrant   # workspace plus one brief per phase
# give the agent each brief, a fresh session per phase unless the case says resume
python3 -B mc.py grade-dir quiet-hours-dst /tmp/entrant/quiet --engine gemini --model <id> \
  --wall-seconds 1500 --total-tokens 812000
```

## Hidden material

Hidden graders are written in `~/.local/state/model-competition/hidden-src/` and committed
only as encrypted bundles in `sealed/`. The key is `~/.local/state/model-competition/hidden.key`.
Copy the key to another machine by a private channel (for example `scp` over Tailscale)
to grade there. Without the key, a machine can run participants and keep their
workspaces, and grading can happen later on a machine that has it.

```sh
python3 -B mc.py keygen          # once per key, never on a second machine that should share results
python3 -B mc.py seal <case>     # after editing hidden source; changes the case digest
python3 -B mc.py digest <case>   # the frozen version used to pair results
```

## Kessik

`mc.py export-b6` writes the first trial of each entrant on each case to a B6 ledger
in the format of `scripts/outcomes/outcomes.py`, with the case digest as the pair
key, and `mc.py b6-report` runs the existing scorecard comparison on it. The
competition ledger is separate from the live B6 ledger; `--print-commands` prints
the `scorecard.py record` lines for anyone who wants a result in the live ledger.
`mc.py crosscheck <run>` reads Kessik's observer database (read-only) and compares
its independent token count for the run's workspace with the runner's count.

## Tests

```sh
python3 -B -m unittest discover -s tests -t .
```

The tests use temporary state and need no model, account or network.
