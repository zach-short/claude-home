# Build a task brief

Run the script on the mini before a role receives its task. Keep decisions, task inputs
and local output outside repositories. Use a separate private account for private work.
The script reads local files. It has no network, launch or publication step.

```sh
python3 -B brief.py task.json decisions --destination local
python3 -B brief.py task.json decisions --destination cloud
python3 -B test_brief.py
```

On success, collect the UTF-8 Markdown from standard output as `task/brief.md`.
On refusal the command returns 2, leaves standard output empty and writes a reason
to standard error. Discard any previous output for that attempt. If local processing
is required, keep the whole task on the mini. A cloud brief is still project material.
It carries no permission to publish.

## Input records

Use one plain JSON file per decision, named `<id>.json`. Store only these files in
the decision directory. This example is a synthetic test record.

```json
{
  "id": "K1",
  "topic": "badge",
  "statement": "Show the test badge only on the home page.",
  "scope": {"repo": "sample", "paths": ["Jobs/Signing"]},
  "status": "confirmed",
  "strength": "rule",
  "check": "E07",
  "source": "Synthetic meeting 4",
  "confirmed": "2026-12-10",
  "decided_by": "Fixture owner",
  "privacy": "project",
  "shareable": true,
  "replaces": null,
  "expires": null
}
```

Use a stable topic ID for each question. Use `rule`, `default` or `taste` for strength.
Write one sentence per decision. Set `check` to a case reference or null for owner
inspection. Include the person who decided and a source reference in the local file.
A draft has null confirmation, expiration and predecessor. A confirmed or retired
record needs a confirmation date. A replacement names its predecessor in `replaces`
and keeps its topic and exact scope. A retirement ends the chain. Use a new confirmed
record to supersede a retirement. A draft cannot replace a decision.

The script rejects missing predecessors, branches, cycles and dates that go backwards.
It rejects multiple current decisions on the same topic in one task, including a
project rule that overlaps a global rule. The person who maintains the records must
assign consistent topics and review the meaning of the text. The script cannot detect
contradictions across unrelated topic IDs.

Use the following task shape. Replace the example digest with the approved SHA-256
of the exact file bytes. The private task producer must pin the complete inventory
for this run. Verify that inventory against the current trusted record set before use.
The digest detects changes since that step. It cannot authenticate the producer.

```json
{
  "role": "plan",
  "goal": "List the next board items.",
  "row": "Item 10. Plan job signing.",
  "contract": "Run the sample signing test.",
  "facts": ["Synthetic project."],
  "excluded": ["Release"],
  "repo": "sample",
  "paths": ["Jobs/Signing/Request.swift"],
  "privacy": "project",
  "cloud_allowed": true,
  "as_of": "2026-12-13",
  "inventory": {"K1": "55c80593e6168de966a8e6926bc8d9cd70c354be2266ee9c2a15fdb3b48794e4"}
}
```

Use one of `plan`, `build`, `check`, `review`, `decide` or `report`. Supply the row
and contract text as single lines. The task producer supplies all affected paths
relative to the repository root. Use the spelling and case in Git. A scope path matches
itself and its descendants at a slash boundary. Use `"*"` for every repository or
`["*"]` for all paths in scope. The script sorts paths and decision IDs. It uses
`as_of` as the run date to make replay deterministic. A matching record expires on
its expiration date. Use null for no expiration.

## Privacy and evidence

Classify each task and record as `private`, `project` or `public`. Set
`cloud_allowed` only after checking all task text, including paths and facts.
Set `shareable` only when the decision ID, strength, statement and check may go
to a cloud model for that project. Private inputs require false. Project and public
inputs also need explicit permission for cloud use. A single restricted matching
decision stops cloud rendering. Neither a skipped private rule nor an older shareable
version can replace it.

Keep the task and inventory with the local attempt record. The ID in the brief
maps to its file and digest. The decision source, author, dates, scope and replacement
history stay in the local records. The script cannot verify a person's authority,
detect a false privacy label or confirm a preference.

The E07 test uses a synthetic K1 and a job signing row. It checks the matching decision
list, the instruction against repeated questions and identical output bytes. It does
not run an agent or judge proposed work. The full E07 evaluation still requires the
second reader and a manual sample.
