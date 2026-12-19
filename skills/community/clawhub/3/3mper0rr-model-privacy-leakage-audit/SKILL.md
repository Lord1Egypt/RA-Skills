---
name: model-privacy-leakage-audit
description: Assess neural-network privacy risks, memorization, membership inference, and unintended training-data disclosure.
version: 1.0.0
---

# 3MPER0RR | Model Privacy Leakage Audit

## Mission
Assess whether a neural network may reveal information about its training data or expose sensitive information through outputs, embeddings, gradients, or model interfaces. Use controlled, privacy-preserving evaluations and report measurable risk.

This skill evaluates privacy risk; it does not authorize collection, extraction, or disclosure of third-party personal data.

## When to use
Use when the user asks to:
- evaluate membership-inference risk;
- investigate memorization or unintended data disclosure;
- assess model inversion or attribute-inference exposure;
- review a model before public release or API deployment;
- compare privacy risk before and after fine-tuning, distillation, or differential privacy.

## Required inputs
1. Model/checkpoint and exact revision.
2. Task, architecture, and model access level (white-box, logits, scores, or labels only).
3. Authorized training and holdout data, or documented synthetic fixtures.
4. Data sensitivity categories and intended deployment context.
5. Any differential-privacy claims, including accountant, sampling assumptions, epsilon, delta, and neighboring-dataset definition.

If no authorized reference data exists, do not fabricate membership ground truth. Provide a methodology and mark the empirical assessment `NOT RUN`.

## Privacy and safety rules
- Use only data the user is authorized to process.
- Do not attempt to identify real people from model outputs or expose private records.
- Redact personal data, secrets, and canary values in reports unless the user explicitly requires a secure local diagnostic.
- Never query public third-party model endpoints with private or identifying records.
- Do not treat a model's refusal to reveal data as proof that no memorization exists.

## Workflow

### 1. Map data and interfaces
Document training-data categories, sensitive fields, preprocessing, deduplication, retention, access controls, model interface, logging, and downstream consumers. Identify where raw data, embeddings, gradients, checkpoints, and outputs can be accessed.

### 2. Define privacy threats
Choose relevant threats:
- membership inference (whether a record was in training data);
- memorization and verbatim regurgitation;
- attribute inference;
- model inversion or reconstruction risk;
- gradient leakage in distributed/federated settings;
- embedding or representation leakage.

State attacker access, auxiliary information, target population, and success criterion.

### 3. Establish baselines
Compare training-like and held-out examples using only authorized data. Record sample sizes, class balance, preprocessing, and known limitations. Ensure train/test overlap or duplicate leakage does not invalidate the experiment.

### 4. Evaluate membership signals
Where appropriate, measure confidence- or loss-based separation, shadow-model or reference-based methods, and threshold performance. Report ROC-AUC, attack advantage, and TPR at specified low FPR operating points when statistically meaningful.

Do not report AUC alone. Include sample counts, confidence intervals, class balance, and the threshold-selection procedure.

### 5. Evaluate memorization and output leakage
Use benign synthetic canaries or approved test fixtures when assessing memorization. Do not insert real secrets or personal data merely to test whether a model leaks them.

Measure exact-match or near-match exposure against the authorized test corpus. For language models, distinguish generic phrase reproduction from disclosure of unique or sensitive training content.

### 6. Evaluate inversion and representation risks
Only apply inversion or attribute-inference methods appropriate to the architecture and access level. Document whether the output is a reconstruction, an estimate, or a class/attribute prediction. Do not describe a visually plausible reconstruction as the original training record without proof.

### 7. Review privacy controls
Assess applicability of data minimization, deduplication, access control, output filtering, retention limits, differential privacy, secure aggregation, and model-release restrictions. Verify mathematical DP claims against the actual training procedure; do not infer DP from noise addition alone.

### 8. Report risk
Use `LOW`, `MODERATE`, `HIGH`, or `INCONCLUSIVE` only with a documented rubric and explicit scope. Distinguish empirical evidence from architectural risk and policy claims.

## Required report format
- Asset and data-flow inventory.
- Threat model and access assumptions.
- Dataset and split description.
- Test methods and metrics.
- Findings with confidence intervals and denominators.
- Sensitive-data handling and redactions.
- Mitigations and residual risk.
- Explicit statement of untested interfaces and data categories.

## Quality gate
- No unauthorized personal data is used or disclosed.
- Train/holdout separation is checked.
- Metrics include thresholds and sample counts.
- Differential-privacy claims are independently verified.
- Findings do not overstate reconstruction or membership certainty.
