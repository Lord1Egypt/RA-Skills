# Metacognitive intervention ledger (template)

> **Monitoring without control is half of Nelson & Narens.** Noticing
> that a judgment might be wrong is monitoring. Doing something about
> it — consulting the record, qualifying the claim, refraining,
> verifying — is control. This ledger exists to answer, with counts,
> whether the control half actually improves decisions, or only
> decorates them.

Files: `metacognitive-intervention-ledger.schema.json` (the shape),
`metacognitive-intervention-ledger.example.json` (synthetic, filled).
Keep your own copy as one JSON object: `entries` as they happen,
`matched_comparisons` when you aggregate.

## Filling an entry

Log at detection time, not in retrospect. An entry reconstructed after
the outcome is known will flatter the intervention.

- **detected_condition / category** — what you noticed about your own
  judgment: uncertain attribution, stale state, fluency without a
  source. The condition is about *you*, never a forecast about a person.
- **initial_judgment** — the judgment as it stood, with `confidence`
  as a probability (0–1), stated before intervening. A confidence
  revised after the fact is a new entry, not an edit.
- **available_interventions** — what you could have done, listed
  before choosing. Include the cheap options (qualify, refrain), not
  only the thorough ones.
- **intervention_selected** — one of the available interventions, or
  `null`. `null` is data, not a blank: monitored, no control applied.
  Those entries are the comparison arm. Do not delete them for looking
  like failures to act.
- **cost** — retrievals, minutes, and anything else spent, including
  attention demanded of another person (see `measure-of-care.md`).
  An intervention that helps at ruinous cost does not help.
- **result_definition** — written before the outcome: what will count
  as improved, unchanged, worsened. Anchored, decidable, dated.
- **result / subsequent_usefulness** — filled at scoring time, then
  again later if usefulness only shows over time. `unscorable` is
  counted, never reclassified. Pending stays `pending`; it does not
  quietly become success.

## Matched comparisons

Periodically aggregate entries into `matched_comparisons`: same
intervention, same task type, matched on a basis stated in
`matching_basis` — and state it before looking at outcomes, or say
plainly that you did not. Report counts with denominators, never a
bare percentage: improved / unchanged / worsened / unscorable, with
and without the intervention. The four counts must sum to `n` in each
arm; if they do not, the summary is broken, not approximate.

Small numbers earn `inconclusive`. That verdict is the instrument
working. An intervention whose matched record shows no difference is
a candidate for retirement, however virtuous it feels — knowing you
might be wrong only counts if it changes what happens next.

Commissioning: see `../COMMISSIONING-TEMPLATES-2026-12-13.md`.
Review date: 2027-01-11.
