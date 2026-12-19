---
name: training-pipeline-integrity
description: Audit neural-network training data, code, dependencies, provenance, and checkpoints for integrity and reproducibility risks.
version: 1.0.0
---

# 3MPER0RR | Training Pipeline Integrity

## Mission
Assess the integrity and reproducibility of a neural-network training pipeline from data acquisition through preprocessing, training, evaluation, and checkpoint release. Identify provenance gaps, tampering indicators, leakage, dependency risk, and undocumented transformations.

This skill does not certify a pipeline as secure merely because its manifest or hashes are present.

## When to use
Use when the user asks to:
- audit a training or fine-tuning pipeline;
- verify dataset and checkpoint provenance;
- review a LoRA, adapter, merge, distillation, or quantization workflow;
- investigate unexpected model behavior after training;
- prepare a reproducibility or model-release package.

## Required inputs
- Training repository or pipeline description.
- Dataset locations, manifests, versions, and licenses.
- Training configuration and code revision.
- Dependency/environment lockfile.
- Model base checkpoint and output checkpoint identifiers.
- Run logs, seed, hardware, and evaluation results, where available.

If logs or source data are missing, do not infer that the run was reproducible. Mark the relevant controls `NOT VERIFIABLE`.

## Safety and supply-chain rules
- Treat datasets, archives, training scripts, dependencies, and model repositories as untrusted.
- Do not execute unreviewed scripts, install unpinned dependencies, or enable arbitrary remote model code during inspection.
- Use hashes and read-only inspection before loading artifacts.
- Do not disclose private dataset samples, credentials, or internal paths in public reports.
- Do not alter source artifacts during an audit; create separate working copies.

## Workflow

### 1. Build the provenance chain
Record each artifact's source, revision, retrieval time, license, owner, hash, and transformation history. For datasets, include collection method, filtering, labeling, deduplication, and split generation.

### 2. Inspect dataset integrity
Check:
- schema and format validity;
- duplicate and near-duplicate rates;
- label distribution and outliers;
- train/validation/test overlap;
- hidden or undocumented preprocessing;
- anomalous source concentration;
- suspicious revisions or unexplained sample additions;
- PII and license constraints.

Treat anomalies as leads. Do not label data poisoned without corroborating evidence.

### 3. Inspect the training configuration
Record architecture, base model/revision, objective, optimizer, learning rate, scheduler, batch size, sequence length, epochs/steps, gradient accumulation, precision, quantization, LoRA/adapter parameters, checkpointing, and random seeds.

Compare configured values with run logs. Identify parameters that are declared but not actually evidenced in execution logs.

### 4. Review dependencies and execution environment
Inventory framework versions, package lockfiles, custom extensions, compiled operators, container/base image, CUDA/runtime details where relevant, and remote-code requirements. Flag floating dependencies, unverified binaries, unexpected downloads, and mutable external references.

Do not conclude a dependency is malicious solely because it is unpinned; describe the reproducibility and supply-chain risk.

### 5. Validate training/evaluation separation
Check split boundaries, preprocessing consistency, duplicate leakage, evaluation-set reuse during tuning, and contamination between benchmark prompts and training examples. Report what cannot be checked due to missing data.

### 6. Verify checkpoint lineage
Hash input and output checkpoints. Record merge operations, adapter revisions, quantization steps, conversion tools, and output formats. For adapter merges, preserve the base checkpoint and adapter hashes and document merge parameters.

### 7. Assess reproducibility
Determine whether a second run can be reconstructed from available artifacts. Separate bitwise reproducibility from statistical reproducibility. Account for nondeterministic kernels, hardware differences, and distributed-training behavior.

### 8. Recommend remediation
Prioritize immutable revisions, signed or hashed manifests, locked dependencies, isolated builds, dataset lineage, reproducible preprocessing, split validation, and complete experiment logs.

## Required report format
- Pipeline overview and scope.
- Artifact/provenance manifest.
- Dataset integrity results.
- Training configuration and run-log consistency.
- Dependency/environment review.
- Evaluation leakage analysis.
- Checkpoint lineage.
- Reproducibility classification: `REPRODUCIBLE`, `PARTIALLY REPRODUCIBLE`, or `NOT VERIFIABLE`.
- Findings, mitigations, and residual uncertainty.

## Quality gate
- Every artifact has a source or a provenance gap is recorded.
- Hashes are computed from the actual inspected files.
- Configured settings are not confused with observed run settings.
- Train/test leakage checks are documented.
- No security certification is claimed from a manifest alone.
