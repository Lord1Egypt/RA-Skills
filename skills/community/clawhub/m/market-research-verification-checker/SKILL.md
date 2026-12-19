---
name: market-research-verification-checker
description: Use when an agent has run Market Research (market-research by ivangdavila) and its output is about to be trusted: verifies that sizing is layered into TAM, SAM, and SOM with shown formulas and confidence, that strong claims rest on at least three evidence families with graded sources, and that the deliverable ends in a decision-ready recommendation rather than a pile of facts. Verification only; it does not do the work the subject skill does.
version: 1.0.0
license: MIT-0
compatibility: Requires the subject skill's output (and, where the subject produces files or state, read access to them). Runs alongside market-research; no writes to the subject's own files.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: market-research
  subject-publisher: ivangdavila
  subject-version: 1.0.1
---
# Market Research Verification Checker

Market Research turns fuzzy ideas into decision-ready evidence through sizing, segmentation, competitor
mapping, pricing checks, and demand validation. Its method is disciplined on paper: start from a written
research brief naming the decision, size the market in TAM, SAM, and SOM layers with formulas and
confidence levels, triangulate at least three evidence families, grade source quality using `evidence-
grading.md`, map competitors with `competitor-analysis.md`, and favour revealed demand over stated
enthusiasm using the methods in `validation.md`. Research reports fail quietly, in inflated numbers and
unlabelled confidence, so this checker holds a finished report against the skill's own core rules before
a decision rides on it.

## What the subject claims

- Every serious engagement starts with a research brief naming the decision, target customer, geography,
   category or substitute set, time horizon, must-answer questions, and evidence bar.
- Market sizing is layered, never a single headline number: TAM for the broad category, SAM for the
   reachable part, and SOM for what can realistically be won in a specific window, with the formula,
   assumptions, and confidence level shown.
- Strong claims require at least three evidence families: market structure data, behaviour data, and
   direct customer evidence, graded on the confidence ladder in `evidence-grading.md`.
- Competition means customer choice, including direct competitors, indirect substitutes, internal
   workarounds such as spreadsheets and manual processes, and future entrants with clear adjacency.
- Revealed demand outranks stated enthusiasm: prepayments, pilots, and switching count as strong signals,
   while "great idea" responses and generic survey positivity count as weak ones.
- Every deliverable ends with a recommendation stating what the evidence supports, what remains
   uncertain, what should happen next, and what would change the recommendation.
- The skill states it does not fabricate customer signals or fake interviews, make hidden outbound
   requests, or access private competitor systems.

## Failure modes this checker watches

**Top-down theatre.** A report that leads with a huge TAM and never separates SAM and SOM, or shows no
formula behind any layer, creates the false confidence the document itself names as its first trap. Big
numbers without arithmetic are marketing, not research.

**Single-family evidence.** A conclusion built only on market reports, or only on interviews, or only on
search trends is fragile by the skill's own rule. Strong claims resting on one evidence family must be
downgraded or sent back for triangulation.

**Unlabelled confidence.** When a census-grade figure and a founder's guess appear in the same typeface
with the same certainty, the reader cannot price the risk. Missing confidence labels, or labels that
ignore the evidence grading rubric, fail the deliverable even when the underlying work was done.

**Segment blur.** Averaging SMB, enterprise, and consumer demand into one conclusion corrupts pricing,
sizing, and positioning at once. A report that never splits by customer type, size, geography, urgency,
or willingness to pay has skipped the segmentation rule.

**Competitor tunnel vision.** Mapping only visible brands while ignoring substitutes and the status quo
workaround understates the real contest for the customer's choice. The spreadsheet the customer already
uses is often the competitor that wins.

**Enthusiasm read as demand.** Treating survey positivity, likes, or interview compliments as validation
contradicts the skill's revealed-demand rule. If no one paid, piloted, pre-ordered, or switched, the
demand claim must be stated as unproven.

## Procedure

1. Find the brief. Confirm the report opens from a research brief naming the decision and the must-answer
   questions, and check that the deliverable actually answers those questions rather than drifting to
   easier ones.
2. Recompute the sizing. For TAM, SAM, and SOM, check that each layer is present, that a formula and
   assumptions are shown, and that the arithmetic reproduces the stated figures. Flag any layer that is a
   bare headline number.
3. Classify the evidence. Sort every source behind the report's strong claims into the three families,
   market structure, behaviour, and direct customer evidence, and confirm each strong claim draws on at
   least three families or is downgraded in the text.
4. Check the grading. Compare the confidence labels against `evidence-grading.md` and confirm weak and
   strong evidence are not presented with equal weight.
5. Audit the competitor map against `competitor-analysis.md`. Confirm it includes substitutes and
   internal workarounds, not only named brands, and that pricing checks cite current pages or dated
   sources rather than stale ones.
6. Audit the demand signals against `validation.md`. Classify each validation claim as revealed or
   stated, and strike or relabel any demand conclusion that rests only on stated enthusiasm.
7. Read the ending. Confirm the deliverable closes with the four-part recommendation: what the evidence
   supports, what remains uncertain, what happens next, and what would change the recommendation.

## Verdict form

`MARKET-RESEARCH-VERIFY: PASS` or `MARKET-RESEARCH-VERIFY: FAIL <mode> <evidence>`, with fields: brief
   present and answered (yes or no), sizing layers recomputed (TAM, SAM, SOM), strong claims with three
   evidence families (count of total), confidence labels matching the grading rubric, competitor map
   including substitutes, demand claims classed as revealed or stated, and the evidence for any fail.

## Worked example

An example run: a report recommends entering a niche, citing a large category TAM, a survey in which most
respondents liked the idea, and three named competitors. The checker finds no SAM or SOM layer and no
formula, evidence drawn from a single family, and a competitor map with no mention of the spreadsheet
workaround the target customers currently use. Verdict: FAIL top-down theatre and single-family evidence,
evidence being the missing sizing layers and the survey-only demand claim. The recommendation returns as
unproven until the sizing is layered and a behavioural signal exists.

## Limits

This checker verifies method: whether the report followed the sizing, triangulation, grading, and
recommendation rules its own skill sets. It cannot re-run the underlying research, interview the
customers, or guarantee that a methodologically sound conclusion will prove right in the market. Source
quality beyond the grading rubric, such as a paywalled report the checker cannot open, is taken as cited,
not confirmed.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "market-research-verification-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
