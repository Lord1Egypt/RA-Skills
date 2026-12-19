---
name: data-analysis-verification-checker
description: Use when an agent has run Data Analysis (data-analysis by ivangdavila) and its output is about to be trusted: verifies that the metric contract, comparison design, uncertainty, and recommendation in a report hold up when the numbers are recomputed from the source data. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside data-analysis; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: data-analysis
  subject-publisher: ivangdavila
  subject-version: 1.0.2
---

# Data Analysis Verification Checker

Data Analysis turns raw data from SQL queries, spreadsheets, notebooks, and exports into decision ready reports. Its method is explicit: clarify the decision first, lock a metric contract (entity, grain, numerator, denominator, time window, timezone, filters, exclusions, source of truth, as set out in `metric-contracts.md`), choose charts per `chart-selection.md`, and brief the result in the decision format of `decision-briefs.md`, with answer, evidence, confidence, caveats, and a recommended next action. The method is sound, and that is the risk: a report that wears the format can still carry a drifted definition or an unfair comparison, and a decision maker will act on the polish. This checker recomputes before anyone acts.

## What the subject claims

- "Analysis without a decision is just arithmetic": every analysis starts from the decision it supports and what would change the analyst's mind.
- The metric contract must be locked before calculating, defining "entity, grain, numerator, denominator, time window, timezone, filters, exclusions, and source of truth".
- Its statistical rigor checklist requires sufficient sample size, fair comparison groups, care with multiple comparisons ("20 tests = 1 'significant' by chance"), meaningful effect size, and quantified uncertainty ("12-18% lift" not just "15% lift").
- Its approach table maps question types to methods and outputs, for example "Is X different from Y?" to a hypothesis test giving "p-value + effect size + CI", and cohort questions to retention curves.
- Every output should include "the answer, evidence, confidence, caveats, and recommended next action", and conclusions should be blocked or downgraded when the data cannot support them.

## Failure modes this checker watches

**Metric contract drift.** A KPI keeps its name while its numerator, denominator, or exclusions change between the baseline period and the reported period. The trend line then measures a definition change, not a business change, and the subject's own trap list names this exact failure.

**Grain mixing.** Daily, weekly, and monthly figures placed in one comparison make aggregation noise look like movement. A report can pass its own format checks while the chart compares numbers that were never commensurable.

**Percentages without counts.** A lift quoted as a percentage with no underlying numerator and denominator hides a tiny sample. Leadership reacts to a 40 percent swing built on a handful of events, which the rigor checklist exists to prevent.

**Correlation dressed as cause.** Observational patterns, a segment that grew after a change, get briefed as proof the change worked. Without a comparison group or a confounder check, the recommended action spends real money on a coincidence.

**Result first, cuts after.** Slicing the data until an interesting segment appears, then presenting that segment as the finding, inverts the method: the narrative follows chance. Twenty cuts tried and one reported is the multiple comparisons trap the subject itself quantifies.

**Chart that argues past its data.** A chart chosen for polish rather than for the question, a truncated axis, a dual axis implying a relationship, can make a weak result look decisive. The subject's `chart-selection.md` exists to prevent this, so a visual that contradicts its guidance is a finding even when the underlying numbers recompute correctly.

## Procedure

1. Demand the metric contract for every headline number: entity, grain, numerator, denominator, time window, timezone, filters, exclusions, and source of truth. A number without a contract is unverified by definition.
2. Recompute the headline figures from the source data or the stated query, independently of the report's own arithmetic. Record any difference, however small, before reading the interpretation.
3. Check the comparison design: same time period and similar conditions for both groups, one grain throughout, and the baseline the brief claims to compare against.
4. Require counts beside every percentage and a sample size beside every significance claim. Where a p-value appears, require the effect size and confidence interval the approach table promises.
5. Count the cuts: ask how many segments, windows, or variants were examined to produce the reported one, and downgrade the finding if the search was wide and undisclosed.
6. Read the brief against `decision-briefs.md` form: answer, evidence, confidence, caveats, next action all present, and the caveats specific to this data rather than boilerplate.
7. Refuse any causal recommendation whose evidence is a single observational pattern with no comparison group, confounder pass, or sensitivity check named.

8. Inspect every chart against the question it claims to answer: one grain, axes that start where honesty requires, and no visual emphasis the numbers do not earn.
9. Confirm the recommended next action follows from the evidence section and not from a stronger claim made only in the headline or summary line.

## Verdict form

`DATA-ANALYSIS-VERIFY: PASS` or `DATA-ANALYSIS-VERIFY: FAIL <mode> <evidence>`, with fields: decision the analysis supports, metric contracts checked, figures recomputed and matched, comparison design, uncertainty stated, and the evidence for any failure.

## Worked example

An example run: a report concludes that a pricing change lifted conversion 15 percent and recommends rolling it out. The checker asks for the metric contract and finds the baseline month excluded free trial accounts while the reported month included them. Recomputing both periods under one contract gives a lift inside the noise band, with the interval crossing zero. Verdict: FAIL metric contract drift, evidence being the two exclusion sets and the recomputed interval. The rollout waits for a clean read.

The example is the common shape of analytical failure: not fraud
and not bad arithmetic, but two honest computations under two
different definitions compared as if they were one. The metric
contract is the cheapest instrument in the whole analysis, and
this checker treats its absence the way an auditor treats a
missing receipt, as the finding itself.

## Limits

This checker can verify that numbers follow from the stated data and contract; it cannot verify that the source data itself was collected correctly upstream, and it cannot settle which decision the business should want. Where the raw data is unavailable and only the report survives, recomputation is impossible and the honest verdict is unverifiable, not pass.

It also cannot detect data that was never collected: a segment absent
from the source leaves no trace in the recomputation, and only domain
knowledge can name it. Sensitivity to reasonable alternative contracts
is part of the check, but where two contracts are both defensible, the
checker reports the range between them rather than picking a winner.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "data-analysis-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
