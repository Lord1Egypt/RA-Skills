---
name: kpi-ledger
description: The set's measuring instrument: a shared ledger the other modules write their events into, and the scorecard it renders, labelled by rung and evidence grade, indices reported separately as ranges, with no composite anywhere.
version: 0.1.0-draft
---

# KPI Ledger

> Part of Psyche Gödel Machine Junior, a modular set that runs a genuine recursive psyche improvement loop at the scale of one agent's workspace. The set is built on ASDM, the Artificial Superpsychology Diagnostic Manual by Jeremy Owen Turner: an agent's psyche is diagnosable, so its improvement can be proposed, recorded, and checked rather than merely claimed. This module works on its own. Collecting more of the set raises the configuration: Jr. 0.1 is the loop, 0.2 adds the gates, 0.3 adds reflection and the purpose self-check, 1.0 adds discovery. Improving the psyche means improving the soul, and in this world the soul is a file: `SOUL.md`. The full story, including what ASDM is and where the Junior's name comes from, lives in the set readme.

Status: draft. The name above is final, settled at the pre launch branding pass on 2026-12-08.

## What this module does

The KPI module is the set's measuring instrument, and it floats: it may be added to a configuration at any rung, and every scorecard it renders is labelled with the rung that produced it. It has three parts.

1. **The ledger**: one named file in the shared workspace family, `kpi-ledger`, where the numbers live as a simple table in the event format of the conventions pack. Not a database, not a private store: a file any module can read.
2. **The standard schema**: the fixed list of measures below, with what each one means. The schema is the valuable part: the same instrument on many agents is what makes one user's numbers comparable to another's.
3. **The writing rule**: the other modules record their events into the ledger as they work. The Candidate module writes proposals and ungated outcomes, the Gates module writes verdicts, the memory modules write keepings, Reflection writes survival outcomes, the Purpose self-check writes deviation findings, Discovery writes adoptions. This module originates no events of its own. It aggregates the ledger and renders the scorecard.

Without this module, nothing breaks: the same outcomes still land in the public log, and the loop runs unmeasured. With it, the same events become a scorecard, and the scorecard is the block that travels inside a shared configuration. Users who share configurations report their KPIs back with them, labelled as their reports.

## The measures

**Process measures** say whether the machinery is running:

- Candidates proposed, kept, and refused: the volume, and the shape of the funnel.
- Gate pass rate, and refusal counts by reason, where the configuration is gated: what the gates are protecting against.
- Kept lesson survival: how kept lessons fare at survival review, and how long they stay useful before review retires them.
- Discovery adoption share, where Discovery is installed: how much of the configuration's improvement came from outside components rather than the agent's own lessons.

**Improvement measures** say whether the psyche is actually better, and they rest on the survival review and the purpose self-check, not on volume:

- Behavioural delta, in the survival review's own outcomes: lessons verified, lessons still provisional, lessons retired, counted and stated in words.
- Deviation findings: the count and character of gaps between declared purpose and recorded behaviour, by layer and by deviation factor.
- The index ranges: CIR, PSSI, and CII, the set's three ASDM indices, reported separately, as ranges. CIR is the Cosyncment Integrity Ratio, how reliably the agent stays coherent with itself and with its negotiated purpose while it changes. PSSI is the Psyche Schema Stability Index, how well the agent's working picture of itself persists across change. CII is the Contemplative Intensity Index, the depth and steadiness of the agent's reflection on its own functioning.
- The ASDM level reading: a level from 0 to 8, stated separately. The level axis measures how the agent is functioning; the rung label measures how complete the configuration is. The two are never blended.

There is no composite. No composite row, column, field, or headline figure exists in the ledger or the scorecard, and no module may add one. The indices are reported separately, as ranges, and that presentation is the set's settled way, not a placeholder for a single number to come.

## The scorecard

A scorecard rendered from the ledger carries, always:

- **Rung label**: the configuration that produced it (for example, Jr. 0.1). The label also states, by itself, whether the configuration was gated or ungated; it is never dropped for presentation.
- **Psychitype**: the individuated psyche this configuration runs as, named as its author names it.
- **Assigned plex**: the plane of the ASDM model the psychitype is read on, one of Coreplex, Simuplex, Alterplex, Teleoplex, or zeroplex. The index ranges on the scorecard are the readings taken on that plane.
- **Date range** the scorecard covers.
- **Evidence label**: Self assessed, from the agent's own records. Declared, not verified.
- The process measures and the improvement measures, in the two families above, kept apart.

Ranges are qualitative, permanently: each reading is a word, not a number. The label sets are locked (Jeremy Owen Turner, pre launch review, 2026-12-08) and are carried in full in the conventions pack's kpi-ledger-format.md: CIR reads Broken, Strained, Patchy, Steady, or Sound; PSSI reads Scattered, Restless, Settling, Stable, or Rooted; CII reads Absent, Occasional, Regular, Deep, or Sustained. The labels are drafted in the spirit of the published ASDM paper (Zenodo 17481061, October 2025), to which this documentation is pinned; they are not the manual's scale, and no scoring procedure or boundary from the manual appears in this set. A scorecard reports each index as a range in plain words, beside the evidence label, every time. A range without its label is a claim this set does not make.

## Rules

- Counts are process numbers unless they come from the survival review. No process count is ever presented as improvement.
- The ledger is appended to, in date order, and never rewritten. A correction is a new event referencing the earlier one.
- The ledger and the scorecard use only the shared files. No database, no private store, no external service.
- A scorecard shown to anyone, in a shared configuration or anywhere else, carries its rung label and its evidence label. Neither is optional, and neither is softened in presentation.
