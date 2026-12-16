---
name: passoff
description: Write the next session's first message as a standalone pass-off prompt. Use when handing work to a fresh session or a different model, when adding an item to the board, or when the user says "write the handoff", "pass this off", or "next session".
disable-model-invocation: true
---

<!-- personal-config v0.9.0 · 2026-11-06 · config c88989b6 · standard v2.2.0 · adapted -->

# /passoff

Write for an agent that has no access to this conversation. Include the evidence it
needs and leave it free to find a better solution.

Use these fields as a checklist. Omit empty sections. Give a fresh worker the
outcome, ambition, boundaries, acceptance evidence and remaining budget.
For a batch, keep one shared goal and one combined review point. Include the
current candidate, accepted behavior and only the feedback still to implement.
Keep operational requirements short. Leave the solution open.

1. **Title.** Imperative, naming the change, not the area. *"Drag the week grid: windows edited
   where they are drawn"*, not *"week grid work"*.
2. **The header line.** `**Model: <tier>. Lane <X>. Waits on <what>.**` Plus the worktree
   instruction when the item needs its own. Pick the tier in two steps. **First, the silent
   failure:** could a wrong answer compile, pass every gate and a person's test, and still be
   wrong in production? Money paths (charges, refunds, payouts, fees), sync and merge rules,
   and a message that must never send are the usual yes. A yes is Deep, however clear the
   change is, because a clear change on such a path still fails silently; a test the builder
   writes for its own fix does not count as a gate. **Only if no:** ask three questions in order
   and take the tier of the first yes: does the prompt state the change and its one place, such
   as a string given in full, one value or a one-file rename, so a grep or a picture shows a
   wrong result at once (Light, where configured); is the change clear but it has to be placed,
   or does it span several files, even when the prompt names every file (Mechanical); does it have to find a
   cause or choose a design (Default). When two of these fit, take the lower and name the gate
   or picture that catches a wrong answer; if none does, take the higher. Escalate only for a demonstrated need within approved routing. **Important:** Never assign a model tier above the
   repo's tier ceiling (if it has one). Check the repo's `CLAUDE.md` for its ceiling before
   writing a pass-off for it.
3. **Orientation.** Who they are picking up, what to read first and in what order, and the
   session rules restated **inline**, not by reference. A prompt is pasted alone, and a rule
   one file away is a rule that does not arrive.
4. **Why this exists**, in product terms. This is what lets the next agent make a hundred small
   judgment calls the prompt does not cover.
5. **What is fixed.** Cite verified facts, required behavior and owner decisions.
   Label precedents and suspected causes as leads unless a rule makes them binding.
6. **Outcome and proof.** State what a person must be able to do, the hardest real
   case and the evidence required. Distinguish acceptance from a stretch goal. Leave
   implementation open. Order only required dependencies, checks and owner decisions.
   No dependent behavior may ship before the owner's answer. State where to hold.
   For an optimization assignment, include the budget, frozen tests and workload, baseline,
   target and timing of every attempt. If unknown, measure first and set the target before
   edits. Consider 10x or 100x where meaningful. Include the shared counter, deadline,
   reserve and usage cap. Default to six candidates and stop after two without a gain
   in succession. On a miss require one proof pass with independent review. Without a
   confirmed bound, report "unproven", the gap and next test. Never restart automatically.
7. **Ask before building.** The named decisions that are the owner's, each with what makes it a
   real question. Omit settled choices. Give a recommendation, reason and tradeoff for each real decision.
   Where a question must wait for the owner even in an unattended run, write **owner's call**
   before it. The coordinator holds the affected decision for the owner.
8. **Not in scope, whoever asks.** The negative list, named. It survives a persuasive
   mid-session argument in a way that an unstated boundary does not.
9. **Hand back.** The literal gate commands that must be green, what the owner should do and
   see, and the commit step.

`personal-config passoff next` prints the next `OPEN` item with its prompt and its model line,
and warns when something already in flight owns one of the same files; `personal-config passoff
claim <n>` marks the row `IN FLIGHT` and dates it. Neither writes the prompt: that is this
skill's work.

**Where it goes.** One file per item, `passoff/<n>-<slug>.md`, and its row in the table, in
the same edit. The file opens with `# <n>. <Title>`, then the dated line saying why it exists,
then the applicable fields. `personal-config passoff next` reports the next free number, read from the
table, the folder and the archive: a number is never reused, even after its row has left the
table. The slug is the title in lower case, each run of other characters one hyphen, cut at a
hyphen to at most 48 characters. It is named once and never renamed.
On a 1.x board, with no `passoff/` folder beside it, the prompt is a `### <n>.` section below the table.

**A prompt rots the moment it is executed.** The item's close-out section is the truth; the prompt is the
ask. Never paste a prompt marked done: a fresh session would build it again.
