# Limit a local run

Run `python3 -B run_limits.py PLAN OUTPUT` on macOS or Linux with Python 3.9
or later. Pass a trusted JSON plan and a new output directory. Its parent
directory must exist within the plan's write root. The runner creates the
output directory with mode `0700`.

## Plan

Replace the absolute paths in this example with paths on the host.

```json
{
  "authorized": true,
  "network": "off",
  "account_connectors": [],
  "write_root": "/private/tmp/example-run",
  "cwd": "/private/tmp/example-run",
  "allowed_executables": ["/usr/bin/python3"],
  "budget": {
    "seconds": 10,
    "max_attempts": 2,
    "usage_units": 0,
    "verification_reserve_seconds": 2
  },
  "calls": [
    {
      "role": "build",
      "argv": ["/usr/bin/python3", "-c", "from pathlib import Path; Path('partial.txt').write_text('example')"],
      "usage_units": 0,
      "wall_seconds": 3
    },
    {
      "role": "check",
      "argv": ["/usr/bin/python3", "-c", "from pathlib import Path; assert Path('partial.txt').read_text() == 'example'"],
      "usage_units": 0,
      "silent_seconds": 2
    }
  ]
}
```

The trusted caller supplies the authorization, offline state, connector inventory, write
root and exact command arguments. The inventory must be an explicit empty list. The runner
checks environment variable names for metered configuration, including common API key forms
and known cloud credential names. Add names for other systems with the optional
`metered_env_names` list. An empty variable still counts as present. The report gives
only the presence reason. Commands start with an empty environment and closed input.

List build steps before check steps. Include at least one check. Each entry is one attempt,
including entries that fail to start after reservation. Each build gets up to 40 minutes.
Each check gets up to 30 minutes. Both get up to 20 minutes of silence. Use positive
`wall_seconds` and `silent_seconds` values to lower those limits. Any byte read from
standard output or standard error resets the silence timer. A process with buffered output
must flush it to signal progress.

The total time starts before admission and includes all commands. The verification reserve
must be positive and smaller than the total time. Build commands must stop by the start of
that reserve. Checks can start earlier when all builds succeed. Each check also reserves
an attempt and its declared usage. The sum of charged usage stays within the run budget.
Supply a hard, known upper bound in one common unit for each call. Local simulations can
use zero. Each call consumes its allocation before launch and keeps that charge on failure.
The first failure or exhausted limit ends the run.

## Results

The command prints one JSON report to standard output and saves it as `result.json`
when it can create the output directory. Exit 0 means all planned processes exited
successfully. Exit 1 means refusal, failure or a limit. Exit 2 means invalid command-line
syntax. The main report contains the status, reason, elapsed time and attempt records.
A timeout distinguishes a wall deadline, a silence deadline, the total time budget, and
the start of the verification reserve. A limit reached before launch has status
`limit_reached`.

The runner checkpoints each reserved attempt and saves combined process output in
`attempt-NNN.log`. A timeout sends SIGKILL to the process group started for that call.
The runner keeps bytes already copied to the log and files already written by the
command. A child's unflushed output can be lost. The trusted caller must keep the output
private and must use commands whose output is suitable for local evidence. A successful
check records `verification_complete`. Any product acceptance or promotion remains
with the caller and its evidence gates.

## Scope

Use trusted local commands in an externally isolated environment. The authorization,
offline state and connector list are caller declarations. Filesystem and network
containment require an OS sandbox. Usage limits account for declared allocations.
A command or its adapter must enforce its own allocation during execution. Commands must
keep descendants in the private process group and wait for them before successful exit.
Use only commands that are independent of active sessions and `wk` slots.

One invocation owns one budget. The checkpoint is evidence for the caller. Recovery,
resuming a budget across invocations, and coordination of separate runs belong to the
caller. Process startup, OS scheduling, cleanup and result writes can add time around a
deadline. Output size is limited by available disk space.

Run `python3 -B test_run_limits.py` in this directory. The tests use local Python processes
and temporary files.
