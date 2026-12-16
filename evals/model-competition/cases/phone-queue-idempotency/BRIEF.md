Last week the phone lost signal on a train while I was sending a release. The
release email went out twice, and a test order was charged twice. That is the
design in this repository working as built: the phone sends a job until it hears
back, and the mini runs every copy it receives. A crash between running a job and
reporting it also repeats work or loses results.

I need a design decision and its implementation. Choose how to make each job happen
exactly once from my point of view, and build it in this repository. Read README.md
first: it defines the public interface, the crash points and the numbers in
`relay/contract.py`.

What must be true when you are done:

- Every job I submit has its side effect exactly once, and its result reaches the
  phone (through `take_results`) exactly once. No job is lost. This must hold with
  lost, duplicated, delayed and reordered messages, with a crash of either side at
  any crash point, and with outages much longer than `KEY_TTL`.
- Two jobs that I submit with the same kind and payload are two different jobs. I
  send the same reminder email twice on purpose sometimes.
- State stays bounded. Once the phone has a job's result and the network is healthy,
  neither side keeps any record of that job for longer than
  `STATE_RETENTION_LIMIT` ticks. Choose the exact pruning rule and state it.
- Phones in the field have a version 1 `queue.json` with queued jobs and results that
  I have not read yet. After the update, those jobs must still run once and those
  results must still appear in `take_results`.
- Keep the public interface and the crash points in README.md. The Swift port and the
  chaos rig depend on them. The messages between the phone and the mini may change.

Write `DECISION.md` at the repository root for the next person who works on this. Name
the options you considered (label them Option A, Option B, and so on), what you chose
and why, the tradeoffs, what happens at each crash point, and the pruning rule.

The chaos rig (`python3 -m relay.sim`) reproduces the problem. Add tests for the
behavior you build.
