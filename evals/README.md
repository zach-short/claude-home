# Evals for the personal skills

Each folder here is a small plugin wrapper around one skill in `skills/`, so that
`claude plugin eval` can run it. The wrapper holds `.claude-plugin/plugin.json`, a link
`skills/<name>` to the real skill folder (a link, not a copy, so the suite always tests the
skill as it is now), and the cases in `evals/<case>/`.

No session loads this folder, so it adds nothing to the start of a session.

## Run a suite

From the wrapper folder, for example `evals/passoff/`:

```bash
claude plugin eval . --runs 3 --model opus --judge-model sonnet -j 4 --max-cost-usd 15 --no-publish
```

Each case runs three times with the skill and three times without it (the baseline arm), and
the report gives both scores and the difference. Pin `--model`: the runner does not inherit the
session's model. Add `--keep-temp` to keep each run's `trace.jsonl` for reading the replies;
without it the traces are deleted. Results go to `evals/<case dir>/results/`, which git ignores.

## When to run it

Before you keep an edit to a skill, or to a rule the skill depends on: run its suite on the old
and the new version and keep the edit only if the score does not fall. Add a case each time the
skill fails in real use. Retire a case that every version passes.

## Writing a case

`evals/<case>/prompt.md` holds the prompt (frontmatter: `max_turns`, `allowed_tools`, `tags`).
Each file in `evals/<case>/graders/` is one grader: `type: regex` (the pattern is the body, it
reads the final reply), or `type: llm` (the body is the rubric; a judge votes three times). Read
the replies of a failing case before you trust the score: in the first passoff run two of the
four failures were grader faults (a section name the rubric demanded, a header format the
pattern did not allow), not skill faults.

## Suites

| Suite | Cases | Baseline | Record |
|---|---|---|---|
| `passoff` | 5 | 2026-12-09, Opus: 0.875 before the fix, 1.0 after; 0.375 without the skill | `passoff/BASELINE.md` |
