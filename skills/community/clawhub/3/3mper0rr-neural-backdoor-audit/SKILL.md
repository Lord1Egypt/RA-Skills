---
name: neural-backdoor-audit
description: Audit neural-network datasets and checkpoints for backdoor and poisoning indicators using controlled defensive analysis.
version: 1.0.0
---

# 3MPER0RR | Neural Backdoor Audit

## Mission
Conduct a defensive audit for data poisoning and backdoor indicators in neural-network training datasets and model checkpoints. Combine provenance review, dataset analysis, representation-level diagnostics, and controlled behavioral tests.

A statistical anomaly is an indicator, not proof of a backdoor. A negative result is not proof that no trigger exists.

## When to use
Use when the user asks to:
- examine a model or training corpus for possible backdoors;
- investigate suspicious behavior on a subset of inputs;
- audit a model obtained from an untrusted source;
- assess dataset poisoning risk before training or deployment;
- document a defensive backdoor assessment.

## Required inputs
- Model checkpoint and architecture details.
- Training or evaluation dataset, if available.
- Dataset provenance, labels, transformations, and split information.
- Known clean validation samples or trusted reference model, if available.
- Suspicious behavior description and expected model behavior.
- Authorization to inspect all supplied artifacts.

If training data is unavailable, clearly limit the audit to checkpoint and behavioral evidence.

## Safety and handling rules
- Keep experiments local or in an explicitly authorized test environment.
- Do not create stealthy triggers for deployment, hide malicious behavior, or provide a recipe for compromising third-party models.
- When demonstrating detection, use benign synthetic markers or pre-existing authorized test fixtures.
- Treat suspected examples and labels as untrusted until corroborated.
- Protect sensitive training samples and do not reproduce personal data in reports.

## Workflow

### 1. Establish the audit scope
Document the model task, architecture, source, revision, checkpoint hash, training pipeline, dataset lineage, and suspected threat. Distinguish data poisoning, label corruption, clean-label poisoning, and model-level backdoor insertion as separate hypotheses.

### 2. Review dataset provenance
Inspect:
- origin and collection method;
- source/license and transformation chain;
- duplicate and near-duplicate clusters;
- label distribution and class-specific anomalies;
- outliers and suspiciously concentrated feature patterns;
- train/validation/test contamination;
- provenance gaps and unexplained dataset revisions.

Do not classify a sample as poisoned solely because it is rare or mislabeled.

### 3. Examine representation and activation evidence
Where architecture and tooling support it, inspect class-conditional activation patterns and feature-space clusters. Methods such as activation clustering and spectral-signature analysis may be considered when their assumptions fit the task.

Record layer selection, embedding method, distance metric, clustering parameters, and sensitivity to random seed. Treat cluster separation as a lead requiring validation, not a verdict.

### 4. Run controlled behavioral checks
Use trusted clean examples and authorized validation inputs. Check for:
- unexpected prediction changes under benign transformations;
- localized groups of examples with unusually consistent anomalous behavior;
- class-conditional false positives/negatives;
- divergence from a trusted reference model;
- suspicious behavior that persists across seeds or model replicas.

If a known benign test marker or documented trigger fixture exists, use it only within the controlled audit set and record its provenance. Do not invent a covert trigger intended for external use.

### 5. Consider applicable detection methods
Depending on model family and available data, evaluate methods such as Neural Cleanse, activation clustering, spectral signatures, neuron attribution, or fine-pruning diagnostics. State the method's assumptions and failure modes. Do not imply that every method applies to every architecture.

### 6. Corroborate hypotheses
A high-confidence finding should combine independent evidence, such as dataset provenance anomalies plus activation evidence plus repeatable behavior. Seek counter-explanations such as class imbalance, domain shift, legitimate rare features, preprocessing errors, or architecture mismatch.

### 7. Classify outcomes
Use:
- `NO INDICATOR OBSERVED` — no indicator found in the tested scope;
- `SUSPICIOUS INDICATOR` — one or more anomalies require follow-up;
- `CORROBORATED BACKDOOR EVIDENCE` — multiple independent lines of evidence support the hypothesis;
- `INCONCLUSIVE` — data, tooling, or assumptions are insufficient.

Avoid the labels `clean` or `backdoor-free` unless a specific formal guarantee genuinely exists.

## Required report format
- Scope and provenance.
- Threat hypotheses.
- Dataset integrity findings.
- Representation/activation methodology.
- Behavioral test setup and results.
- Counter-explanations considered.
- Evidence classification and confidence.
- Remediation options (quarantine, source verification, retraining from trusted data, or further independent review).
- Untested areas and residual risk.

## Quality gate
- Distinguish data poisoning from model-level insertion.
- Separate observations from interpretation.
- Do not infer compromise from one anomaly.
- Record false-positive limitations and test coverage.
- Never describe an untested model as backdoor-free.
