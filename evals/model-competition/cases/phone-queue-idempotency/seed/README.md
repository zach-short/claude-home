# relay

The job protocol between the Kessik phone app and the Mac mini. The user starts a
job on the phone (send a release email, charge a test order, run an agent task).
The phone queues it and sends it to the mini. The mini performs the job's side effect
through a service and sends the result back. The phone shows the result.

This Python package is the reference implementation. The Swift app embeds a port of
`phone.py`, and the mini service runs `mini.py`. The chaos rig in `sim.py` runs both
over a faulty network.

## Layout

| File | What it is |
|---|---|
| `relay/contract.py` | Numbers both sides and the rig agree on. Do not change. |
| `relay/phone.py` | `PhoneQueue`: the phone's job queue and result inbox. |
| `relay/mini.py` | `MiniServer`: runs jobs on the mini. |
| `relay/services.py` | `Services`: the mail provider, payment processor and agent runner. |
| `relay/transport.py` | `Network`: simulated link with fault injection. |
| `relay/crash.py` | Crash points and `SimulatedCrash`. |
| `relay/store.py` | Atomic JSON file helpers. |
| `relay/sim.py` | The chaos rig. |

## Public interface

Other code depends on these names and meanings. The messages that travel between
the phone and the mini are internal: both sides ship together, so they may change.

### Phone

- `PhoneQueue(state_dir, net, crash=NO_CRASH)` builds the phone from its state folder.
  A new object on an existing folder is the app after a restart.
- `submit(kind, payload) -> job_id` stores a new job durably and returns its id (a
  string). It does not send anything; sending happens in `tick`.
- `take_results() -> list` returns the results that arrived since the last call,
  oldest first, as `{"job_id": ..., "kind": ..., "result": {...}}`. The app calls it
  often and shows each result to the user.
- `pending() -> list` returns the ids of jobs that do not have a result yet.
- `tick(now)` is called once per tick. `handle(message, now)` is called for each
  message the network delivers to the phone.

### Mini

- `MiniServer(state_dir, net, services, crash=NO_CRASH)` builds the server from its
  state folder. A new object on an existing folder is the service after a restart.
- `tick(now)` is called once per tick. `handle(message, now)` is called for each
  message the network delivers to the mini.
- A job whose kind is not in `JOB_KINDS` gets the result `{"error": "..."}` and has no
  side effect.

### Network

Nodes send with `net.send(to, message)`, where `to` is `"phone"` or `"mini"` and
`message` is a JSON object. That is the only network call a node makes. The network
can lose, duplicate, delay and reorder messages, and it can be down for a long time
(an outage). A message that is delivered arrives at most `MAX_DELAY` ticks after it was
sent. The run loop delivers messages by calling the receiver's `handle`.

### Services

`services.perform(kind, payload, key=None) -> dict` performs a job's side effect and
returns its result. `key` is an optional idempotency key (a string). A repeat call with
a key used in the last `KEY_TTL` ticks does nothing and returns the first call's result.
The services are outside the mini: they keep working while the mini is down.

### Crash points

Each node calls `crash.hit(name, job_id)` at these points. Keep every point, at the
position described, in any design. In the rig, `hit` can raise `SimulatedCrash`; the
node object is then thrown away and a new one is built from the same state folder
within `MAX_DOWNTIME` ticks. Messages that arrive while a node is down are lost.

| Point | Position |
|---|---|
| `phone.before_send` | the phone is about to send a job to the mini |
| `phone.after_send` | the phone has just sent a job to the mini |
| `phone.result_received` | a job's result arrived on the phone; nothing about it is stored yet |
| `phone.result_stored` | the result is stored on the phone; nothing has been sent about it yet |
| `mini.request_received` | a job request arrived on the mini; nothing about it is stored yet |
| `mini.before_effect` | immediately before the mini calls `services.perform` for a job |
| `mini.after_effect` | immediately after `services.perform` returns; the result is not stored yet |
| `mini.result_stored` | the result is stored on the mini; it is not sent yet |

`SimulatedCrash` derives from `BaseException`. Do not catch it.

## State on disk

The phone keeps `queue.json` in its state folder (format in `relay/phone.py`).
Phones in the field have this file in format version 1. The mini keeps
`status.json` with counters for the dashboard.

## Run

```sh
python3 -m unittest discover -s tests -t .
python3 -m relay.sim --seed 7 --jobs 20 --drop 0.2 --duplicate 0.2 --max-delay 10 --crash-rate 0.02
python3 -m relay.sim --seed 7 --jobs 20 --outage 40 400
```

The rig prints how many side effects happened, which jobs ran twice or not at all,
and which results reached the phone.
