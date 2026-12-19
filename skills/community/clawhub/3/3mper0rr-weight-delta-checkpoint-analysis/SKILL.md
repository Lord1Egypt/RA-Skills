---
name: weight-delta-checkpoint-analysis
description: Compare neural-network checkpoints at tensor and layer level to quantify weight drift, fine-tuning deltas, and model changes. Use after training, between checkpoints, or when auditing a derived model against its base.
license: MIT-0
metadata:
  author: 3MPER0RR
  version: 1.0.0
  category: neural-network-training
---

# Weight Delta and Checkpoint Analysis

## Purpose

Measure how model parameters change between two compatible checkpoints. This skill supports fine-tuning audits, checkpoint selection and investigation of unexpected model drift.

## Required inputs

- Baseline checkpoint and candidate checkpoint.
- Architecture/configuration and exact tensor naming conventions.
- Dtype, quantization and shard metadata.
- Information about adapters, merged weights, vocabulary resizing or changed heads.
- Training step/epoch for each checkpoint where available.

## Procedure

### 1. Establish comparability

- Confirm architecture family, parameter naming and expected tensor shapes.
- Confirm both checkpoints represent the same base revision or document the difference.
- Separate adapters from full model weights; do not compare adapter tensors directly to unrelated base tensors.
- Identify intentionally added, removed, resized or tied parameters.
- For quantized checkpoints, account for quantization format and dequantization error; do not treat different quantizers as direct floating-point deltas.

### 2. Align tensors

Build an explicit name-to-name mapping. Report exact matches, shape mismatches, missing tensors, unexpected tensors and ignored buffers. Never silently pair tensors by position when names differ.

### 3. Compute weight-delta metrics

For each aligned tensor and layer, calculate where feasible:

- `ΔW = W_candidate - W_base`;
- absolute L2 delta norm `||ΔW||₂`;
- relative delta `||ΔW||₂ / max(||W_base||₂, ε)`;
- cosine similarity between flattened weights;
- mean, standard deviation, min/max and quantiles of the delta;
- fraction of changed/zero/non-finite elements;
- spectral or singular-value summaries only when computationally justified.

State the exact dtype and whether metrics were computed on stored or dequantized values. Use sampling only when clearly labeled.

### 4. Interpret the result

- Large delta does not automatically mean degradation; relate it to training duration, method and task metrics.
- Small delta does not automatically mean no functional change; small changes can affect sensitive directions or normalization statistics.
- Layerwise concentration may indicate targeted fine-tuning, adapter merge effects or an unexpected modification.
- Compare behavior with a fixed evaluation set before making quality claims.

### 5. Detect integrity problems

Flag non-finite tensors, unexpected shape changes, missing shards, abnormal per-layer delta concentration and unexplained changes to embeddings or output heads. Separate confirmed corruption from unusual but potentially intentional model changes.

## Output format

- Checkpoint identities and compatibility decision.
- Tensor alignment summary.
- Per-layer delta table, sorted by relative delta and absolute delta.
- Global summary with caveats about model size and scale.
- Unusual tensors and evidence.
- Behavioral evaluation needed to interpret the deltas.

## Safety and data-integrity rules

- Treat both checkpoints as read-only inputs.
- Never rewrite weights during analysis.
- Preserve hashes and exact checkpoint revisions.
- Do not publish private weights, training data or proprietary tensor contents.

## Completion criteria

A comparison is valid only when tensor alignment and compatibility are documented. If the checkpoints cannot be reliably aligned, report the comparison as inconclusive rather than presenting misleading delta statistics.
