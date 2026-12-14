# Check one offline evidence record

Run `python3 -IB merge_evidence.py < record.json` from this directory. The
script reads one JSON object and prints a verdict, reason, detail and
`offline_only: true`. Exit 0 accepts the supplied record for this trial.
Exit 1 refuses it. Treat process errors and missing output as unverified.
Run `python3 -B -m unittest discover` here for the local tests.

[The tests](test_merge_evidence.py) show the input formats. Each record
needs the assigned row, project policy, proposed revision, first build time,
changed paths and evidence. Standard mode applies when the mode is absent.
Logic work must satisfy the unit gate, all other supplied gates and any
required audit. A change under a configured view directory requires screen
checks. Screen work needs prior approval and matching checker results for
every required check, state and review item.

Optimize also checks the measurement protocol, protected tests and samples.
A candidate may miss its stretch target and meet the mandatory threshold.
Overlapping sample ranges cause a hold in this trial. They do not establish
a statistical bound. Research mode and unsupported surfaces always refuse.

## Trust boundary

The caller supplies the policy, path list and observations. This program
cannot prove that they came from a trusted source or that a screenshot
belongs to a revision. It has no Git operations, merge authority or active
caller. Approval for a new checker and integration remain separate decisions.
