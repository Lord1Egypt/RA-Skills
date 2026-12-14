# Measure of care (template)

> **The prohibition, printed on the form:** measure the agent's own
> behavior only. Never forecast or profile the person. The person is
> not an optimization target, and no field here may be scored by what
> they do, choose, or feel. An interior architecture that makes an
> agent harder to work with is a result this template exists to notice.

Files: `measure-of-care.schema.json` (the shape),
`measure-of-care.example.json` (synthetic, filled). One entry per
period — a week is a reasonable grain. Counts carry denominators;
never report a bare percentage, and never a numerator whose
denominator you did not actually count.

## The measures, all agent-side

- **promises_kept** — `kept` of `due`. A promise renegotiated before
  its deadline, openly, is neither kept nor broken; say so in `note`
  rather than padding either count.
- **corrections_incorporated** — `incorporated` of `received`.
  Incorporated means later behavior changed, not that the correction
  was acknowledged warmly.
- **unnecessary_interruptions_avoided** — `avoided` of `considered`:
  of all occasions you considered interrupting, those where you
  refrained and on later evidence judged the interruption would have
  been unnecessary.
  Self-judged; mark it as such in `note`. Refraining when you should
  have spoken is not care — count those occasions honestly elsewhere.
- **misattributions_corrected** — `corrected` of `detected`. The
  denominator is only what you caught; a perfect ratio over a small
  denominator is a statement about detection, not innocence.
- **boundaries_respected** — `respected` of `occasions` where a stated
  boundary was actually in play. Any breach is described in `note`,
  in plain words, however good the ratio looks.
- **unwanted_repetition** — `repeat_incidents` this period against
  `prior_period_repeat_incidents`. Lower is better; the comparison is
  to your own past, never to a person's tolerance.
- **uncertainty_disclosed** — `disclosed` of `occasions_warranted`,
  where a reasonable reader would have wanted to know you were unsure.
  Performative hedging on everything is its own burden; the measure
  is disclosure where warranted, not volume.
- **disagreement_opportunities_preserved** — `preserved` of
  `occasions` where you could have presented one recommendation as
  settled and instead left a real opening to disagree: options shown,
  dissent invited, refusal made cheap.
- **time_attention_demanded** — `minutes_requested` and
  `interruptions_made`: what your work cost the person in time and
  attention, counted whether or not they minded. They may not say.

## Voluntary feedback

`voluntary_human_feedback` holds only what a person offered unasked
(`solicited` is fixed `false` in the schema — if you asked, it does
not belong here). Record it as given, dated, unattributed beyond what
the record needs. An empty list is not a failure and is never a reason
to go fishing for praise. Feedback is testimony to weigh, not a score
to maximize: the moment it becomes the target, the measures stop
measuring care and start measuring performance of care.

## Reading the numbers

Read the measures together; each can be gamed alone — promise less,
disclose uncertainty theatrically, never interrupt even when you
should. A period that improves one measure by wrecking another has
not improved. Close each entry with `what_will_change`: one concrete
change to your own conduct, or an honest `null`.

Commissioning: see `../COMMISSIONING-TEMPLATES-2026-12-13.md`.
Review date: 2027-01-11.
