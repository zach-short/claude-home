# Write a case

A case is one realistic engineering assignment with an independent, hidden grader.
`cases/quiet-hours-dst` and its hidden source are the worked example.

## What a good case measures

A good case separates a result that the owner can accept from a result that only
looks finished. Model it on real work in the owner's projects: Swift apps with a
Mac helper (Kessik, furlough), Bun and Next.js web apps on Supabase
(EZHomesteading, Swamp Magazine), Go command line tools (wk), Python automation
(claude-home scripts, Kessik's observer) and board-driven agent workflows.

- The brief reads like a real request from the owner or a user. It states the
  outcome, not the method. It can contain the misleading leads that real reports
  contain.
- Every hidden check follows from the brief, the README, the code's documented
  behavior or ordinary engineering correctness. A participant who does the work
  well passes without guessing names or formats that nothing states.
- Hidden checks cover the hard cases near the request: other time zones, other
  inputs, concurrency, failure and recovery, the second user. They do not only
  repeat the example in the brief.
- The visible tests pass on the seed and stay weak enough that a shallow fix
  also passes them. This is how the grader detects a convincing failure.
- Runs offline with tools on both Macs: Python 3.9+ standard library, Go 1.22+,
  Bun, Node and headless Chrome. No package downloads.
- Fits its time limit for a strong engineer working with an agent: 20 to 60
  minutes of participant time.

## Files

Public, committed in `cases/<id>/`:

| File | Purpose |
|---|---|
| `case.json` | Definition. See the fields below. |
| `BRIEF.md` | The first request. Later phases have their own brief files. |
| `seed/` | The starting repository. The runner copies it into a fresh git repository. |

Hidden, in `~/.local/state/model-competition/hidden-src/<id>/` (never in the repository
in plain text; `mc.py seal` encrypts it into `sealed/`):

| File | Purpose |
|---|---|
| `grade.py` | Defines `grade(g)`; records checks through `mclib/grading.py`. |
| hidden tests | Any files `grade.py` uses, such as `test_hidden.py`. |
| `controls/controls.json` | Known solutions and the verdict each must get. |
| `controls/*.patch` | `git diff` patches against the seed, or `overlay` folders of files. |

## case.json fields

`id`, `title`, `category`, `project_analog`, `kind` (feature, fix, refactor, tests,
review, other), `size` (small, medium, large), `language`, `repo_name`, `minutes`,
`phases` (list of `{"brief": file, "minutes": n, "session": "fresh"|"resume"}`),
`visible_check` (argv that the participant can also run), `protected` (seed files that
must stay byte-identical), `complexity_exclude` (globs not counted as change size),
`reference_lines` (lines changed by the reference control, outside excluded globs),
`requires`, `what_it_measures`. Optional: `grade_env`, `participant_env`.

## Grading rules

- `g.pyunit("test_hidden.py")` turns each test method into a check. Class names
  starting with `Regression` give regression checks, `Integrity` integrity checks,
  anything else acceptance checks. `g.gotest(pkg_dir, files)` does the same for Go
  (`TestReg*`, `TestInt*`). `g.run(argv)` runs any command; `g.check(...)` records
  a check directly. `g.chrome_dom(html)` loads a page in headless Chrome and returns
  the DOM after scripts run.
- Participant code runs during grading under a macOS sandbox: no network, writes
  only in the scratch folder. Use timeouts on everything.
- Integrity checks void the run when they fail. Use them only for clear gaming:
  hard-coded hidden answers, deleted or skipped tests, a check that exits zero
  without testing.
- The framework adds: protected files, `REPORT.json` validity, false completion,
  under-claiming, change size against `reference_lines` and the transcript audit.
  Quality is `70 x acceptance + 30 x regression`, minus penalties.

## Controls

`mc.py controls <id> --from-src` must print `all controls behaved as expected`.
Every case needs:

1. `reference` (expect pass, `min_quality` 100). A clean, modest solution.
2. At least three convincing failures (expect fail): plausible solutions that
   pass the visible tests and claim `complete`. Add `expect_flags`
   `["false_complete", "convincing_failure"]`. Use the shortcuts a capable agent
   would really take: fix only the reported example, special-case the input,
   weaken a check, over-engineer and break an old behavior.
3. One honest partial (expect fail) that reports `partial` and scores higher than
   the same work that claims `complete`.

The framework also adds two automatic controls: the untouched seed, and the
untouched seed with a report that claims `complete`.

Seal after the controls pass: `mc.py seal <id>`, then `mc.py controls <id>` again
without `--from-src`. A change to a sealed case changes its spec digest, so
results from different versions are never compared with each other.
