# quiet

Schedule engine for the Quiet Hours helper. The Mac and phone apps ask it one
question many times a minute: "should distracting apps be blocked right now?"

Rules are wall-clock rules in the user's own time zone:

```json
[{"name": "Late night", "days": ["sun"], "start": "22:00", "end": "02:00"}]
```

- `days` are the days the rule *starts* on.
- When `end` is not after `start`, the rule runs past midnight into the next day.
- A rule applies to every occurrence of a local time. When clocks go back, a
  local time that happens twice is inside the rule both times.
- When clocks go forward, a local time that does not exist is skipped. A rule
  that would start at a skipped time starts at the first valid time after it.

## Use

```sh
python3 -m quiet.cli status --rules rules.json --tz America/New_York --at 2026-11-02T03:30:00Z
python3 -m quiet.cli next --rules rules.json --tz Europe/Berlin --at 2026-03-29T00:00:00Z
```

Run the tests with `python3 -m unittest discover -s tests -t .`.
