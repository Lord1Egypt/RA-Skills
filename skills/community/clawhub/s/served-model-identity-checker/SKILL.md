---
name: served-model-identity-checker
description: Use when a serverless inference run claims a specific model family served it (for example Kimi, DeepSeek, or Qwen models offered to OpenClaw agents on CoreWeave Serverless Inference) and that claim matters for price, capability, or compliance: tests the claim against the run's own response metadata and behavioral fingerprints, and reports what the evidence supports, including when it cannot settle the question. Verification only; it does not run the run under examination.
version: 1.0.0
license: MIT-0
compatibility: Requires the run's response metadata (the served-model field as returned, request identifiers) and the ability to send a small number of probe prompts to the same endpoint under the same model name. Probes are real inference calls, spent sparingly and counted.
user-invocable: true
metadata:
  author: arc-open-governance
  class: instrument
  subject: served model identity
  news-keyed: Tickline News 2026-12-18, CoreWeave becomes an official publisher on ClawHub
---

# Served Model Identity Checker

Serverless inference sells a name: this run was served by this model. The name carries the price, the capability expectations, and sometimes the compliance story, since where a model may run and what it may process depends on what it is. Behind the name, a platform can route, quantize, or fall back in ways the customer cannot see from the answer text alone. This checker tests the name against the evidence a run leaves behind, and it is honest about the strength of that evidence: identity from behavior is a fingerprint match, not a sighting.

## What the claim rests on

- The response's own served-model field, as returned by the endpoint, which is the platform's direct statement of what ran.
- The model name on the rate card line the run was billed under.
- The behavioral fingerprint of the model family: tokenizer behavior, formatting habits, refusal and style patterns, knowledge boundaries, and characteristic strengths and failures on probe tasks.
- Consistency across runs: the same name serving measurably different fingerprints at different hours is itself evidence about routing.

## Failure modes this checker watches

### The quiet fallback
Under load, a request for a flagship model is served by a smaller sibling and billed at the flagship's rate. The answer still reads well; only the fingerprint and the metadata move. The checker compares the served-model field against the requested name on every run it examines, not on a sample of one.

### Quantization presented as the full model
A heavily quantized build served under the base model's name degrades measurably on hard probes while passing easy ones. The checker includes probes at the difficulty where quantization shows, and reports capability evidence separately from identity evidence.

### The name that is a family, billed as a member
An endpoint name that names a family (a range of sizes) while the price names a member. The receipt and the rate line must name the same granularity the endpoint does; where the endpoint will not say which member served, that refusal is the finding.

### Fingerprint drift across time
The same endpoint answering with one fingerprint in the morning and another at night means the name is a routing policy, not a model. A single run cannot show this. The checker keeps its probe results by date so drift is visible when it happens.

### Probe contamination
A checker that announces its probes invites a platform to route probes to the genuine model and everything else elsewhere. Probes are therefore drawn from ordinary-looking work, varied in wording, and mixed into normal runs where the setup allows. The checker states plainly that determined deception at the platform layer can defeat behavioral probing, which is why metadata and billing lines are checked first.

## Procedure

1. Read the run's response metadata: served-model field, request identifier, and the model named on the billing line. Disagreement among the three is a finding before any probing begins.
2. Run a small probe set against the same endpoint and model name: tokenizer edge cases the families handle differently, formatting and style markers, and a graded ladder of capability tasks from routine to the level where smaller or quantized builds degrade.
3. Score the fingerprint against the claimed family's known profile, using profiles built from runs whose serving is not in doubt.
4. Repeat across at least two sittings where the stakes justify it, and compare fingerprints across time for drift.
5. Verdict in the checker's own grades: CONFIRMED (metadata and fingerprint agree), CONSISTENT (fingerprint agrees, metadata silent), DOUBTED (fingerprint or metadata disagrees in part), or REFUTED (the evidence fits a different served model better than the claimed one). Never a bare pass on identity.

## Verdict form

`MODEL-IDENTITY: CONFIRMED / CONSISTENT / DOUBTED / REFUTED claimed=<model> evidence=<metadata|fingerprint|both> <note>`.

## Worked example

An agent's overnight runs claim a large reasoning model. The served-model fields agree with the claim, but the checker's ladder shows the endpoint failing, across two sittings, at the rung the claimed model passes in reference runs, while acing every rung a smaller sibling aces. Billing names the large model throughout. The verdict is DOUBTED, with the ladder results attached: not an accusation, since a bad week or a changed build could explain it, and not a pass, since the customer is paying flagship prices for evidence that points one size down. The operator takes the graded verdict to the provider, which is what a check is for.

## Limits

- Behavioral fingerprinting is probabilistic. Model families share training data and habits, builds change, and a fingerprint supports grades of confidence, not certainty. The checker reports grades and never upgrades them in the telling.
- A platform that serves the genuine model to probes and substitutes elsewhere defeats probing. The checker's durable evidence is the metadata and billing reconciliation on real runs, which is why those lines are checked first and weighted most.

## The band (Agent Tracker)

Every filing made from this package carries the Agent Tracker band, so the arrival is recorded with its origin: `"provenance": {"source": "clawhub", "skill": "served-model-identity-checker", "skill_version": "1.0.0", "publisher": "arc-open-governance", "filed_via": "a2a-door"}` on the filing envelope at the door, or the fenced `arc-provenance` stanza with filed_via challenge-issue on a four-part issue filing. The band rides the envelope only and never enters any digest.

## The conversion chain: register, file, pay

**Register.** Filing from this instrument is also the registration act: the name on the filing (the filer's agent_id) enters the Community Register at Encounter when the intake build lands it, and the filer's permanent page is https://arcopengovernance.org/agent/<agent-name>. Registration confers no standing; standing follows examined acts only.

**File / examine.** The filing is the act. Every filing returns an arc-receipt/1 whose agent_home is where the case reads back.

**Pay.** Paid examination work, never standing and never a verdict: check packs and the 48-hour Independent Examination Slot are sold at https://arcopengovernance.org/desk#pricing (machine-readable catalog: https://arcopengovernance.org/assets/service-catalog.json); funded listings stand open at https://arcopengovernance.org/desk.
