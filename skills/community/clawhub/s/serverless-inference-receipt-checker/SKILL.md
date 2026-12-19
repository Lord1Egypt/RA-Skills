---
name: serverless-inference-receipt-checker
description: Use when a serverless inference run (for example an OpenClaw agent running Kimi, DeepSeek, or Qwen models on CoreWeave Serverless Inference) issues a run receipt and that receipt will be filed, billed against, or cited later: checks the receipt for completeness and internal consistency, that every field it states agrees with every other and with the run record it summarizes. A receipt that contradicts itself proves nothing. Verification only; it does not run inference.
version: 1.0.0
license: MIT-0
compatibility: Requires the run receipt as issued and the run record it summarizes (usage, model, timing, finish reason). No writes, no credentials.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: serverless inference run receipt
  news-keyed: Tickline News 2026-12-18, CoreWeave becomes an official publisher on ClawHub
---

# Serverless Inference Receipt Checker

A run receipt is the smallest unit of trust in serverless inference: one document that says this agent ran this model, spent these tokens, paid this cost, at this time, and finished this way. Receipts get filed, attached to work, and cited months later by people who were not there. This checker reads a receipt the way an auditor reads any instrument: does it carry the fields a receipt needs, and do those fields agree with each other and with the run record behind them.

## What a receipt claims

- Identity: a run identifier unique to this run, the serving model, and the requesting agent or account.
- Time: when the run started and ended, in a stated time standard, with a duration the two endpoints support.
- Usage: prompt, completion, and cached token counts that match the run's usage record.
- Cost: the amount charged, consistent with the usage and the model's rates (the cost checker's recomputation is the deep form of this line).
- Outcome: a finish reason, completed, length-limited, filtered, or errored, that matches what the run actually returned.

## Failure modes this checker watches

### The receipt that cannot be found again
A receipt with no run identifier, or an identifier that resolves to a different run, is a story, not a receipt. The checker confirms the identifier is present, well formed, and resolves to the same run the receipt describes.

### Timestamps that disagree with the run
A receipt stamped in a different hour than the run record, or a duration shorter than the run's own generation time at the model's known speeds, has been assembled from pieces of different runs or rounded into fiction. Time fields must agree with each other before they can agree with anything else.

### Usage copied from the request, not the run
A receipt generated from the request's parameters rather than the run's outcome states the maximum tokens asked for, not the tokens served. The tell is usage that matches the request exactly on a run whose finish reason says it stopped early.

### Cost and usage from different versions of the run
Retries and fallbacks can leave a receipt whose cost comes from the final attempt and whose usage comes from the first. Each field can be genuine and the receipt still false, because no single run had all of them. The checker looks for the seams: attempt counts, fallback markers, model changes mid-run.

### The silent model swap
A receipt naming the requested model where the run record shows a fallback or a smaller variant served part of the run. The receipt must name what served, not what was asked for; the model-identity checker is the deep form of this line.

## Procedure

1. Inventory the receipt's fields against the claim list above. Missing fields are findings by name; a receipt cannot pass on fields it does not carry.
2. Check internal consistency: duration against endpoints, cost against usage at the pinned rate card, finish reason against delivered length.
3. Check the receipt against the run record field by field. Every disagreement is a finding with both values stated.
4. Confirm the run identifier resolves to this run through the provider's own lookup, where one exists.
5. Verdict per section, then overall: a receipt passes only when identity, time, usage, cost, and outcome all hold together.

## Verdict form

`RUN-RECEIPT: PASS` or `FAIL <section> receipt=<value> record=<value>`; sections named separately when they split.

## Worked example

A receipt states a completed run: 8,000 completion tokens, finish reason complete, cost in line with both. The run record behind it shows the completion was cut at the 8,000 token request limit, finish reason length, and the delivered text ends mid-sentence. The receipt's numbers are real and its outcome is wrong: the run did not complete, it was stopped, and the work it fed into was built on a truncated answer nobody flagged. The checker fails the receipt on outcome, and the filing that cites it is corrected before it counts.

## Limits

- The checker verifies that a receipt is complete and consistent. A consistent receipt can still summarize a run whose underlying counts are wrong; consistency is necessary, not sufficient, and the token and cost checkers cover the deeper questions.
- Identifier resolution depends on the provider keeping a lookup. Where none exists, that line is UNVERIFIABLE and the receipt's standing is stated as such.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "serverless-inference-receipt-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
