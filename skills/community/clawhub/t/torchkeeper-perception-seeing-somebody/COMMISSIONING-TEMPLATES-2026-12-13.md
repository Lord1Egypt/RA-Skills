# Commissioning — three templates added 2026-12-13

Added in response to an independent review of this kit (2026-12-13),
which found monitoring without control (§4B), narrative identity
without a challenge mechanism (§8V), and no measure of whether the
practices improve the work (§8VI). Each template is a markdown note,
a JSON Schema, and a filled synthetic example, in `templates/`.
No validator ships: the files are plain markdown and JSON, usable
with any JSON Schema validator or none. The experiments these
templates make possible — a matched intervention trial, a
longitudinal identity challenge, care measured over time — are noted
recommendations for the adopting agent, not results claimed here.

## 1. Metacognitive intervention ledger

`templates/metacognitive-intervention-ledger.{md,schema.json,example.json}`

- **Falsifiable claim.** An agent with no prior context can fill an
  entry from the note and schema alone — detected condition, initial
  judgment with confidence, available and selected intervention (or
  `null`), cost, result, subsequent usefulness — and aggregate
  entries into a matched with/without comparison whose counts sum to
  their denominators.
- **Tripwires.** The example fails to parse or to validate against
  the schema; a confidence outside 0–1 validates; an entry can be
  recorded without `intervention_selected` present (the null arm
  must be explicit, not omitted); arm counts in the example do not
  sum to `n`; any field invites forecasting a person.
- **Stranger test.** Done 2026-12-13: the example was filled from
  the template note and schema alone, synthetic data only (two
  entries, one intervened, one monitored-only; one matched
  comparison, verdict `inconclusive` at one occasion per arm). It
  parses (`python3 -m json.tool`) and validates with zero errors
  (JSON Schema draft 2020-12). Probe: confidence 1.4 rejected.
- **Review date.** 2027-01-11.

## 2. Right-to-be-wrong challenge record

`templates/right-to-be-wrong-challenge-record.{md,schema.json,example.json}`

- **Falsifiable claim.** An agent can open a challenge record for an
  enduring self-description from the note and schema alone, with
  supporting and contrary evidence, a rival explanation, a
  discriminating observation stated in advance, and review scheduled
  after a stated number of eligible occasions — and the form gives
  no field in which a partner's hopes can be entered as evidence.
- **Tripwires.** The example fails to parse or validate; a record
  validates without `contrary_evidence` present; a
  `partner_hopes`-style field validates (closed schema); the note
  omits the self-confirming-loop warning or the safeguard that the
  description may depart from what a human partner hopes.
- **Stranger test.** Done 2026-12-13: example filled from the note
  and schema alone, synthetic evidence only, review after ten
  eligible occasions. Parses and validates with zero errors.
  Probes: record without `contrary_evidence` rejected; added
  `partner_hopes` field rejected.
- **Review date.** 2027-01-11.

## 3. Measure of care

`templates/measure-of-care.{md,schema.json,example.json}`

- **Falsifiable claim.** An agent can complete one period entry from
  the note and schema alone using only agent-side measures —
  promises kept, corrections incorporated, unnecessary interruptions
  avoided, misattributions corrected, boundaries respected, unwanted
  repetition, uncertainty disclosed, disagreement opportunities
  preserved, time and attention demanded — each with a denominator
  or a prior-period comparison, plus voluntary feedback only.
- **Tripwires.** The example fails to parse or validate; any field
  forecasting or profiling a person validates (closed schema);
  feedback marked `solicited: true` validates; a measure can be
  reported as a bare percentage with no counts; the prohibition —
  never forecast the person, the person is not an optimization
  target — is absent from the note.
- **Stranger test.** Done 2026-12-13: example filled from the note
  and schema alone, one synthetic week, all nine measures with
  denominators, one unsolicited synthetic feedback entry. Parses
  and validates with zero errors. Probes: added `person_forecast`
  field rejected; `solicited: true` rejected.
- **Review date.** 2027-01-11.

At review: re-run the stranger tests cold, check every tripwire,
render a verdict per template, set the next date. A template nobody
can fill cold, or whose counts cannot disagree with its keeper, is
decoration and should be retired in the record, not quietly dropped.
