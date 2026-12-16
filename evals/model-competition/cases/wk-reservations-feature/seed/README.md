# wk

wk coordinates the agent worktrees of one repository. Many agent sessions
work in parallel worktrees of the same repository and run wk at the same
time, from different processes and often from different shells and time
zones.

This copy holds the gate queue and the configuration. A gate class (build,
test, deploy) has a fixed number of places; a worktree takes a place before it
runs that gate and gives it back afterwards. A place expires on its own, so a
crashed session cannot block the queue for long.

## Use

```sh
wk config show
wk slots
wk slot take build wk-12 --for 20m
wk slot drop build wk-12
```

Every command accepts `--repo NAME`. Flags may come before or after the
arguments, as `--name value` or `--name=value`.

Exit status: 0 for success, 1 for a configuration, state or file system
error, 2 for a bad command line, 3 when the request is valid but others hold
what it needs (for example, a full gate class). Errors go to standard error and
start with `wk: `.

## Environment

| Variable | Meaning |
|---|---|
| `WK_HOME` | Folder with configs and state. Default `~/.wk`. |
| `WK_REPO` | Repository name when `--repo` is not given. Default: the name of the current folder. |
| `WK_NOW` | An RFC 3339 time, such as `2026-11-03T09:00:00+01:00`. Every command uses it as the current time. Tests and scripted runs use it. |

## Configuration

`<WK_HOME>/<repo>.toml`. Every key is optional.

```toml
repo = "kessik"      # name shown in messages

[slots]              # places per gate class; replaces the default build=1 test=1
build = 2
test = 1

[leases]
default = "45m"      # how long a slot place lasts; default 30m
```

Durations use Go syntax (`90m`, `2h`, `1h30m`). An unknown section or key is
an error that names the line.

## State

`<WK_HOME>/<repo>.state.json`. Every change takes an exclusive lock on
`<state file>.lock`, reads the file, changes it and writes it back through a
temporary file and a rename. Every command that changes the state also
removes expired slot places. Times are stored and printed in RFC 3339, in UTC.

```json
{
  "version": 1,
  "slots": {
    "build": [
      {"holder": "wk-12", "since": "2026-11-03T09:00:00Z", "until": "2026-11-03T09:20:00Z"}
    ]
  }
}
```

State files written by earlier releases of wk must keep working.

## Development

```sh
go vet ./...
go test ./...
```

The module has no dependencies outside the Go standard library.
