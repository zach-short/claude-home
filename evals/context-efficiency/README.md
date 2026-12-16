# Context efficiency for AI software engineering

This folder measures where coding agents spend context, tests tools that remove the waste, and
prices each lever on 30 days of real local sessions (Claude Code and Codex, 2026-11-16 to
2026-12-16). Everything runs offline with Python 3 and no dependencies. Quality comes first:
a lever counts only if it keeps the facts the next action needs.

The short answer: the large token totals are mostly the same context re-read at a small price.
Context-only levers can cut the price-weighted cost by about 13% to 28% in a replay of real
sessions, and no context-only lever can pass 76% under API prices. A 90% to 99% cut needs less
output and fewer repeated requests (less rework), or cheaper models for work that allows them.

## What the reported totals mean

A run's token total, as Kessik or a provider dashboard reports it, is the sum, over every model call, of
uncached input, cache writes, cache reads and output. In the 30-day window 97% of that sum was
cache reads for Claude and 98% for Codex. On Opus 5.5 a cache read costs 0.05 of an input token,
so the price-weighted cost is 10.5% of the raw count for Claude and about 13.6% for Codex (Codex
ratios are an assumption, see `tools/usage_ledger.py`). Each new token was re-read 33 times on
average in Claude sessions and 43 times in Codex sessions.

Kessik stores the raw sum, so its rankings follow how long sessions run and how large their
context is, more than what they cost. A run's own mix should be measured before its total is
converted, because a run with many short workers has more cache writes than the average.

Subscription allowances do not publish how they weight cache reads. Every weighted figure here
uses API price ratios as a proxy. If an allowance counted cache reads at full weight, the
context levers below would be worth about 25% to 33% instead (the `raw-count` replay rows).

## Where the cost goes (Claude, API price weights)

| Part | Share of weighted cost |
|---|---|
| Cache reads (context re-read on every request) | 46% |
| Cache writes (new content, worker starts, rebuilds) | 30% |
| Output (including thinking) | 24% |

Context carried per request: median 156K tokens, 90th percentile 296K. Of all context tokens,
about 37% is the context of each session's first request, about 21% is earlier model output
read again, about 19% is tool output read again, and the rest is unattributed (prompts,
reminders, loaded skills, resumed history). The independent review (`results/floor-review.md`)
notes that the first figure includes each worker's brief, that tool output is counted as
characters divided by 4 and is probably low, and that model output is high if the harness
strips old thinking.

Workers carry 72% of the weighted cost. Their median first request is 61K tokens, while the
owner's own instruction files are about 4K tokens; the rest is the harness prompt, tool and MCP
schemas and the brief. A tenth of workers start at 11K tokens or less in the same harness,
so a lean start is possible today. Cache rebuilds (a prefix written again after it was already
paid for) are 31% of Claude cache writes.

Tool output is 19% of Claude context and 51% of Codex context. Bash produces 64% of Claude tool
output and Read 29%. Repeated reading of the same file is small: 2.9% of Read output repeats a
read in the same session and 4.4% repeats a read by another worker of the same lead.

Priced by model, Opus workers are 55% of Claude cost, Fable (leads and workers) 26%, and Sonnet
under 4%. This was not part of the replay, but it is the largest lever outside context.

## Lifecycle replay

`tools/replay.py` replays every recorded request with a counterfactual context size. It keeps
each request and its output, so a lever is credited only for context it removes, never for
doing less work. It charges extra requests for rediscovery after a reset and for reading the
full log after a digest miss. It reproduces the baseline exactly with no lever.

| Lever (output held fixed) | Claude | Codex |
|---|---|---|
| Workers start at 20K tokens | 10.4% | n/a (no worker sessions) |
| Every session starts at 20K | 16.2% | n/a |
| Digest tool output above 4,000 chars, 5% miss | 5.3% | 23.6% |
| Same, at the measured 33% case miss rate | 0.1% | 12.0% |
| Reset with a capsule at 100K growth, 30K rediscovery | 9.8% | 18.2% |
| Reset, 60K rediscovery and 6K extra output | 1.2% | 6.2% |
| Reset at 60K growth, 60K rediscovery | -7.1% | 0.9% |
| No cache rebuilds (upper bound) | 8.0% | 1.1% |
| Prefix, digest and reset, defaults | 23.9% | 26.8% |
| Same, pessimistic settings | 13.4% | 13.1% |
| All four, defaults | 28.1% | 27.6% |

The pessimistic and default rows bracket the result because rediscovery cost, digest misses and
capsule quality are not measured live. Resetting too early costs more than it saves.

The replay had two defects that inflated the reset figures, both found during this work: resets
could repeat on every request when rediscovery exceeded the threshold, and requests after a
real compaction were priced as free. Both are fixed and covered by tests that fail on the old
code. Numbers made before the fixes are not used here.

## The ceiling, and why 90% needs more than context

With the same requests and the same output, removing all context leaves the output cost, so a
context-only lever saves at most 1 minus the output share: 76% for Claude and 87% for Codex under
API weights. The independent review reproduced this and corrected one premise: fewer requests
do not raise the ceiling unless output also falls. If each session's first-request context is
treated as irreducible, the ceiling drops to 48% (Claude) and 72% (Codex).

So a 90% to 99% cut cannot come from context management alone under API weights. The routes that
pass the ceiling are less output (fewer repair rounds, no repeated work, shorter reports), a
cheaper model for work that allows it, and allowance weights that count cache reads more than
the API does. The replay holds output fixed and does not credit any of these. A raw-token cut of
90% or more is easy to show, because cache reads are 97% of the raw count, but it says little
about cost.

## Tools

All tools are provider-independent: plain files, JSONL and a shell interface that any agent
can call.

- `tools/usage_ledger.py report [--since DATE] [--json OUT]` decomposes local Claude Code and
  Codex usage into new and re-read tokens, cache rebuilds, first-request context, tool and model
  output re-read shares, and re-reads of the same file. It reads only numbers, tool names,
  timestamps and result lengths. Read paths are reduced to salted digests.
- `tools/task_ledger.py` keeps an append-only record of goal, requirements, decisions, ruled-out
  approaches, evidence and open problems. `capsule` prints the current state with replaced values
  removed; `check handoff.md` lists live requirements that a free-form handoff omits.
- `tools/ctx_digest.py run -- <command>` runs a command, saves the full output to a log file
  and prints a digest with the log path. Experimental, see below.
- `tools/replay.py` prices levers on recorded sessions, as above.

Tests: `python3 -B -m unittest discover -s tests` (13 tests).

## Workload results

The workloads and scorers were frozen and committed before any candidate was written
(`FROZEN.md`, commit 7127b20). Facts are exact strings that the next action needs, and the
candidate code never reads the keys.

### W1: command output (`bench/score_w1.py`)

Twelve real outputs from python3, go, node, swiftc, grep and git, then two held-out sets of 10
and 12 cases built by separate agents that could not see the digest.

| View | Tuning recall | Held-out 1 recall | Held-out 2 recall | Tokens vs raw, large outputs |
|---|---|---|---|---|
| Raw output | 1.000 | 1.000 | 1.000 | 1.00 |
| Head and tail 40 lines | 0.533 | 0.771 | 0.345 | 0.17 to 0.38 |
| Tail 80 lines | 0.507 | 0.857 | 0.345 | 0.17 to 0.37 |
| Digest, candidate 1 | 1.000 | 0.857 | not run | 0.05 to 0.14 |
| Digest, candidate 2 | 1.000 | 1.000 (seen) | 0.759 | 0.05 to 0.17 |

The digest is twice as good as truncation on the hardest set, but it fails the frozen 0.95
acceptance. It misses plain lines that only the task makes important: one 500 status among
300 log lines, a revert commit in a log of 300, a changed value in a config diff. No signal word
marks them, so a digest that does not know the task cannot find them. The search stopped after
two candidates (one gain, one without a verified gain) under the bounded protocol. The digest is
kept as an experiment; it is not a safe default.

### W2: handoff between phases (`bench/score_w2.py`)

Four disposable assignments with corrections, decisions, ruled-out approaches, evidence and
open problems, buried in real tool output (150K to 260K tokens each).

| View | Live facts kept | Stale values | Tokens vs transcript |
|---|---|---|---|
| Full transcript | 1.000 | 6 present, with their corrections | 1.000 |
| Last 20 messages | 0.000 | 0 | 0.060 |
| First message and last 10 | 0.069 | 2 | 0.031 |
| Capsule from the ledger | 1.000 | 0 | 0.001 |

The capsule keeps every live fact and no replaced value at 0.1% of the transcript. This holds
when the agent records each fact as it appears. Whether agents do that, and whether they act
correctly on a capsule, is not shown here and is the main open question.

## What is proven and what is not

Proven offline: what the totals are made of; the 76% and 87% ceilings under API weights
(independently reproduced); the size of each lever when output is held fixed, within the
bracket above; the ledger capsule's retention on scripted histories; the digest's retention on
three sets.

Not proven: any effect on the subscription allowance (weights unknown); the quality of real work
done from a capsule or a digest; rediscovery cost after a reset; savings from less output or
cheaper models. These need the matched live comparison that the independent evaluation agent
owns. `HANDOFF-kessik.md` lists the arms and measures.

## Files

- `FROZEN.md`: frozen workloads, scorers and acceptance criteria.
- `workloads/`: W1 cases and keys (tuning and two held-out sets), W2 generator and keys. W2
  transcripts are rebuilt with `python3 -B workloads/w2_handoff/make_scenarios.py`.
- `bench/`: scorers. `tools/`: the tools. `tests/`: unit tests.
- `results/floor-review.md`: the independent review of the ceiling and replay.
- `HANDOFF-kessik.md`: integration notes for the Kessik Mac agent.
- `private/` (ignored): the aggregate ledger, replay output and search counter for this machine.
