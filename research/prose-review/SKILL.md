---
name: prose-review
description: Edit original prose for the intended reader and check for stray invisible characters. Use when drafting or revising documents, messages, reports, website copy or app text. Keep routine chat, verbatim transcription and code outside this review.
---

# Review prose before delivery

Use the existing style rules for this project. Keep the review proportional to the
text. A button label needs a clear verb and the right outcome. A report needs a
traceable claim. Respect review-only requests and frozen evaluation prompts.

## Read as the recipient

Decide what the reader wants to know or do. Lead with that information when it helps.
Keep the detail that makes this piece specific. If the same sentence would work for
any product or person, replace it with a supported fact or cut it.

Use writing samples only when provided or approved for this audience and privacy class.
Borrow rhythm and register. Never borrow facts from a voice sample. Keep a sentence
that already works. Read the whole passage once for repeated openings, staged drama,
abstract praise, unexplained jargon and a closing that repeats the opening. Revise only
where the reader benefits.

For fiction, look for an explanation after the scene already made the point. Keep
intentional ambiguity, structure and voice. Never add a twist or personal experience
just to sound human.

## Preserve the record

Compare against the source. Check names, amounts, units, dates, uncertainty, attribution,
negation and promises. Preserve direct quotations, citations, required disclosures,
link targets, code, data and metadata. Retain the author's actual position. If a needed
fact is absent, flag it or leave it out. Never invent a source or an author's experience.
Keep private material local. Do not upload text to a detector or promise a score.

## Check the text

For a written UTF-8 deliverable, scan the file locally. For copy inside code or a rich
document, review only the authored prose, using a local text extraction when available.
Use the script beside this skill. From its directory, run
`python3 -B scripts/scan.py FILE`. Use `-` for standard input. Inspect flagged positions.
They can be deliberate, especially in other languages, typography and scientific text.
A reported character says nothing about authorship.

For an accidental zero-width space in newly written plain English, use
`python3 -B scripts/scan.py --clean-plain -` on just that passage. It returns a candidate.
Exclude names, quoted material, code, URLs and markup. Compare before applying any edit.
Leave ambiguous cases alone. Check changed text again. Keep the original when the user
asked only for review. Return the requested writing without a process report unless a
material issue remains or the user asks for one.
