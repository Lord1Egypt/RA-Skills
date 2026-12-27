# Offline ATS Checks

What this bundle checks without a network call, a paid API,
or a fake score. Every check here is deterministic. Every
check reports pass or fail, or a labeled estimate. None of
them predicts how any hiring system will rank a resume.

## The labeled estimate

Keyword coverage is an estimate of wording overlap between
the resume and the posting. It is always labeled, in full,
next to the figure:

> Labeled estimate: this counts wording overlap between the
> resume and the posting. It measures wording, not how any
> real hiring system will rank the resume.

Rules for the label:

- Never present a single headline number without it.
- Never call a coverage figure a score about a hiring
  system. The bundle's own wording is "keyword coverage
  estimate", always with the word "estimate".
- Split required coverage from preferred coverage, and show
  the exact missing terms. A single blended number hides
  which must-haves are missing, which is the only part
  that matters.
- Internal draft-quality targets (for example the fit
  gate's 70 percent must-have threshold) are labeled as
  internal targets. They are not employer outcomes.

## Checks that work offline

### Keyword coverage estimate

Deterministic extraction from the posting: required terms
from requirement sections, preferred terms from
nice-to-have sections, whole-word matching against the
resume text. A synonym table applies only when the user
confirms it, and only the confirmed pairs. See
`scripts/keyword_coverage.py`. The report lists each of
the top 15 posting keywords as NAILED, WEAK, or GAP, with
the exact missing terms shown.

### Formatting parse checks

Checked by hand against the draft, per
`skills/honesty-check/SKILL.md`:

- Single column.
- Standard section headings.
- No tables, columns, graphics, or text boxes.
- Real selectable text throughout.
- Links shown as visible text rather than embedded
  hyperlinks alone, so they survive parsing.
- Contact block complete.

### Section presence check

Contact info, summary, experience, education, skills. Each
present or absent. Absent is a finding, fixed in the draft.

### PDF round-trip text check

Export the resume, read the text back the way a parser
would, two ways: in drawing order and in visual line order,
top to bottom. Compare both readings with the source text.
Internal quality thresholds, adopted from published
practice for this kind of check:

- Token recall 95 percent or above.
- Header recall 100 percent.
- Word-pair recall 95 percent or above.

These thresholds check that the export reads back cleanly.
They are internal quality checks on the export process.
They say nothing about employer outcomes, and the audit
report must never imply otherwise. If a threshold fails,
the export is broken. Fix the export, never the facts.

### Evidence trace check

Every skill, metric, employer, title, and date in the draft
must appear in the master profile or in session-confirmed
answers. See `scripts/evidence_check.py`. Failures block
delivery of the final copy.

## What must never be claimed

- A 0 to 100 figure presented as how a real hiring system
  (Workday, Greenhouse, Lever, Taleo, iCIMS, Ashby, or any
  other) will rank the resume.
- "Passes ATS" guarantees, "100 percent parse rate" claims,
  or ranking predictions.
- Interview or offer promises of any kind.
- Any figure that hides that it is an estimate.

Grounding for the ban: published ATS tools state plainly
that no tool can reproduce a real hiring system's internal
ranking. This bundle agrees, and says so in every report.
A coverage estimate that is labeled honestly is useful. A
coverage estimate dressed as a ranking is a fabrication,
and this bundle's headline rule forbids fabrication.

## Deterministic keyword extraction

The coverage script's extraction rules, stated so its
output can be checked by hand:

1. Split the posting into required and preferred sections
   by heading words (requirements, must have, required
   versus nice to have, preferred, bonus, plus).
2. From requirement lines, take tokens of 3 or more
   characters, plus hyphenated tokens, dropping a small
   stopword list (the, and, with, for, you, will, etc.).
3. Match whole words only, case-insensitive, against the
   resume text. A term inside a longer word does not count.
4. Synonyms apply only from a confirmed synonyms file, in
   the form `canonical = alias1, alias2`, one pair per
   line. Unconfirmed synonyms never apply silently.
5. Report counts per split, plus the exact missing terms,
   sorted. No blending, no headline number without the
   label.
