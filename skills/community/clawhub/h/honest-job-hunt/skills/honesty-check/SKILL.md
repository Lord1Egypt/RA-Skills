---
name: honest-job-hunt-honesty-check
description: |
  Verify a draft before delivery: the offline evidence trace,
  the formatting and parse checklist, and the PDF round-trip
  text check, with failures blocking the final copy. Use on
  every tailored resume and cover letter before it is delivered.
license: MIT
metadata:
  version: "0.1.0"
---

# Honesty Check

A draft is not a final copy until it passes this stage. The
checks are deterministic and offline: no model judgment, no
paid API, no upload. A failure is a finding with a location,
never a silent fix. Fix findings by correcting the draft
against the master profile, or by removing the claim. Never
fix a finding by inventing a source.

## Inputs

- The draft file (resume or cover letter, plain text).
- `master-profile.md` with evidence IDs.
- Optional: the answers file with `[A1]` session answers.
- Optional: the exported PDF, for the round-trip check.

## Steps

### 1. Evidence trace

Run the checker:

```text
python3 scripts/evidence_check.py check draft.txt --master master-profile.md --answers answers.md
```

It verifies, in order:

1. Every bullet carries an evidence pointer (`[E3]` or
   `[A2]`). A bullet without one is a finding.
2. Every number in a bullet appears in the master profile
   or the answers file, digit for digit. An inflated number
   is a finding, and the finding quotes both numbers.
3. Every skill named in the skills section appears in the
   master profile or the answers file. A skill with no
   source is a finding. A learning item without its
   concrete step is a finding.
4. Every employer, title, and date range in the experience
   section appears in the master profile.
5. No hidden text: no zero-width or invisible characters,
   no white-on-white or zero-size markup, no off-page text.
   Any of these is a finding, and the draft is rejected
   outright, because hidden text is a gaming attempt even
   when the writer meant it innocently.

Exit code 1 means findings. List every finding with its
line number. Do not deliver the draft until the checker
exits 0.

### 2. Formatting and parse checklist

Check by hand, against `references/ats-checks.md`:

- Single column, no tables, no columns, no graphics, no
  text boxes.
- Standard section headings: Contact, Summary, Experience,
  Education, Skills, or the close equivalents the template
  uses.
- Real selectable text throughout. Nothing is an image of
  text.
- Contact details as visible text, not embedded hyperlinks
  alone.
- Contact block complete: name, email, phone, city,
  LinkedIn URL.
- No placeholder text remains: no `[x]`, no `TODO`, no
  bracketed fill-in, no lorem ipsum.

Each item is pass or fail. A fail is a finding, fixed in
the draft.

### 3. PDF round-trip text check

When a PDF is exported, read it back the way a parser
would, two ways: in drawing order and in visual line order,
top to bottom. Compare both readings with the source text:

- Token recall 95 percent or above.
- Header recall 100 percent: every section heading in the
  source appears in both readings.
- Word-pair recall 95 percent or above.

These thresholds are internal quality checks on the export
process, adopted from published practice. They say the PDF
reads back cleanly. They say nothing about how any hiring
system will rank the resume, and the audit report must never
imply otherwise. If a threshold fails, the export is broken:
fix the export (fonts, columns, encoding), never the facts.

A minimal round-trip check can be run by hand: export, copy
all text out of the PDF, and compare it with the source,
line by line. The planted-fault eval suite in `tests/`
covers the checker's fault cases, not the PDF tooling, which
depends on the user's local exporter.

### 4. Planted-fault thinking

Before delivery, ask: if this draft contained one planted
fault, an inflated number, an unclaimable skill, a claim
with no evidence, hidden text, or an out-of-order PDF,
would this stage have caught it? The test suite proves the
checker catches its fault cases. This question is the human
half of the same discipline: read the draft once as a
skeptical recruiter, checking each number and each skill
against what you actually did.

## Output

One of two results, stated plainly:

- PASS: the checker exits 0, the format checklist passes,
  and the round-trip check passes where a PDF exists. The
  draft may be delivered as a final copy. Fill the trace
  result into the audit report.
- FINDINGS: the list of findings, each with a line number
  and the evidence it contradicts. The draft stays a draft.
  Return it to the tailoring stage with the findings.

Never deliver a final copy with open findings. Never waive a
finding without the user's explicit words, recorded in the
audit report.
