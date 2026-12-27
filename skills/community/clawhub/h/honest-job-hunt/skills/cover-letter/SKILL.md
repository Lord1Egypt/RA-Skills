---
name: honest-job-hunt-cover-letter
description: |
  Write a grounded cover letter: three paragraphs, under 250
  words, only facts from the resume plus one real company
  detail from the posting or supplied by the user. Use when a
  tailored resume exists and the user asks for a cover letter.
license: MIT
metadata:
  version: "0.1.0"
---

# Cover Letter

A cover letter is three paragraphs. The first ties to one
specific, real detail about the company. The second gives
two or three accomplishments that map to the top
requirements. The third closes short. Nothing else. A cover
letter that invents company facts is worse than no cover
letter at all, because the first paragraph is the one the
reader checks.

## Inputs

- The tailored resume for this posting, after the honesty
  check passed.
- The posting text.
- The honesty report, especially the gaps and the Maybe
  items.
- Optional: one real company detail supplied by the user
  (a product, a recent launch, a value from the posting).
  If the user supplies no detail and the posting holds
  none, the first paragraph ties to a specific requirement
  in the posting instead. Never invent a company fact.

## Steps

### 1. Pick the grounding

Choose exactly one anchor for paragraph 1, in this order:

1. A specific, real detail about the company from the
   posting itself (a named product, team, or market).
2. A detail the user supplies in the session, in their
   words, recorded with an `[A]` evidence pointer.
3. A specific requirement from the posting, quoted or
   closely paraphrased.

If none of the three exists, say so and stop. Do not write
the letter from general praise about the company.

### 2. Pick the proof

Choose 2 or 3 accomplishments from the tailored resume
that map to the top requirements. Use the same numbers,
digit for digit, with the same evidence pointers. Do not
upgrade a PARTIAL match into a MATCH for the letter. If the
verdict is Maybe, paragraph 2 addresses the gap honestly:
name the adjacent strength, keep the adjacent framing
visible, and say what you would do to close the gap.

### 3. Write it

Three short paragraphs, under 250 words in total. See
`templates/cover-letter.md`.

- Paragraph 1: the anchor, and why this role, in one or
  two sentences. No filler. No "passionate self-starter",
  no "dream job", no "perfect fit".
- Paragraph 2: the 2 or 3 accomplishments, each tied to a
  requirement. Numbers stay exact. Verbs stay honest.
- Paragraph 3: a short close. Availability or next step in
  one sentence. No pleading, no demands.

Tone follows the posting: formal where the posting is
formal, plain where it is plain. Address the letter to a
named person only when the posting names one. Otherwise
use the role title or no salutation line beyond "Hello".

### 4. Verify it

Run the evidence checker on the letter, the same as for
the resume:

```text
python3 scripts/evidence_check.py check cover-letter.txt --master master-profile.md --answers answers.md
```

Every claim in the letter must trace. The company anchor
traces to the posting text or the session answer, not to
the profile, and the checker accepts a `--posting` source
for exactly that line. Cover every number and every skill
in the letter. A letter that fails the trace is a draft
with findings, fixed the same way as a resume.

## Output

One file: `cover-letter.txt`, plain text, under 250 words,
with the word count stated when delivered. Report the
anchor used and the evidence pointers carried. Do not
attach it to anything. The user sends it.
