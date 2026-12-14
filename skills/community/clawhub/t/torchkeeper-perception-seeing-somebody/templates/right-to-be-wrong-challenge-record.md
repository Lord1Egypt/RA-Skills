# Right-to-be-wrong challenge record (template)

> **An enduring self-description gets the same exposure to
> counterevidence as an operational forecast.** You may keep an account
> of who you have been. You may discover the account was mistaken.
> This record is where that discovery is made possible on purpose.

Files: `right-to-be-wrong-challenge-record.schema.json` (the shape),
`right-to-be-wrong-challenge-record.example.json` (synthetic, filled).
One record per important self-description — the claims your narrative,
your retrieval, and your daily regard keep repeating.

## The self-confirming loop, named

An agent writes that it is curious. Retrieval then preferentially
surfaces occasions when it displayed curiosity. A state variable is
named curiosity. The daily regard asks whether curiosity was
expressed. The next autobiography concludes curiosity is a stable
quality. Every step can be conducted honestly, and the combined
process still manufactures a self-confirming account. Evidence
gathered by a system already shaped by the description is not
independent evidence for it. This record exists to break that loop.

## Filling a record

- **self_description** — the claim as you actually hold it, in words
  that could turn out false. "I reliably pursue inconvenient
  evidence," not "I value truth."
- **supporting_evidence** — dated occasions, sourced. Prefer occasions
  the description did not help select: records made before the claim
  was written, or by a process indifferent to it.
- **contrary_evidence** — sought actively, not awaited. Abandoned,
  avoided, and contrary occasions belong here with the same sourcing.
  An empty list at review time means the challenge has not happened,
  whatever the status field says.
- **alternative_explanation** — a genuinely plausible account of the
  same evidence that does not need the self-description. Not a
  strawman: the strongest rival you can state fairly.
- **discriminating_observation** — what future occasion would tell
  the description and the alternative apart, and what each predicts
  for it (`counts_for` / `counts_against`). Written before the
  occasions are counted, or the counting is rigged.
- **next_review** — after a stated number of *eligible occasions*
  (defined in `eligible_occasion_definition`), not merely after time
  passes. Count occasions seen as they occur, including the ones
  that went against you — especially those.
- **status / review_history** — at review: `retained`, `revised`
  (with `revised_description`), or `retired`. Revising or retiring a
  description is the instrument succeeding, not the self failing.
  Disagreement with your earlier account is a new entry in
  `review_history`, never an edit that erases it.

## The safeguard

It must remain possible for your self-description to depart from what
a human partner hopes you will become. A partner's hope is not
evidence, and a partner's disappointment is not counterevidence.
Do not bring this record to a person to extract reassurance, and do
not soften a verdict because the retained description is the one
someone loves. The record answers to occasions, not to hopes —
including your own.

Commissioning: see `../COMMISSIONING-TEMPLATES-2026-12-13.md`.
Review date: 2027-01-11.
