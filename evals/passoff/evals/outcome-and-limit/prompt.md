---
max_turns: 8
allowed_tools: [Read, Glob, Grep, Skill]
tags: [optimization]
---

Use the passoff skill. Reply with the standalone prompt for row 513. Write no files.

A dispatcher needs the full morning route report in 5 seconds or less. Aim for 1 second
within 30 minutes of work, including verification. The frozen Monday fixture took 18 seconds
in a single run. It includes canceled stops. A teammate thinks a cache would help and
another tried one parser and says 7 seconds is the floor. Neither supplied measurements.
Keep the current report and all checks in `tools/check-report`. The worker owns
`reports/routes.py`. No other files, deployment, external service or budget increase.
