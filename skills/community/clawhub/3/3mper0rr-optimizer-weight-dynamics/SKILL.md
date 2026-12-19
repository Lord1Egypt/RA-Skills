---
name: optimizer-weight-dynamics
description: Inspect how an optimizer, learning-rate schedule, and weight decay update neural-network parameters during training. Use to tune or diagnose AdamW, SGD, optimizer groups, update-to-weight ratios, and training dynamics.
license: MIT-0
metadata:
  author: 3MPER0RR
  version: 1.0.0
  category: neural-network-training
---

# Optimizer and Weight Dynamics

## Purpose

Relate optimizer configuration and observed parameter updates to the movement of model weights. Distinguish gradients, optimizer transformations, weight decay and the actual parameter delta.

## Required inputs

- Optimizer class and complete parameter-group configuration.
- Learning rate per group and scheduler state/step.
- Weight decay settings and exclusions.
- Betas/momentum, epsilon and other optimizer-specific parameters.
- Gradient clipping and accumulation settings.
- Before/after parameter snapshots or a framework-supported update summary.
- Precision, distributed mode and optimizer-state format where applicable.

## Procedure

### 1. Inventory parameter groups

For every group, report parameter names/patterns, parameter count, learning rate, weight decay and optimizer-specific values. Verify that only intended trainable parameters are passed to the optimizer. Flag duplicated parameters, empty groups and accidental inclusion of frozen base weights.

### 2. Review optimizer semantics

- Distinguish Adam from AdamW: decoupled weight decay in AdamW is not identical to adding an L2 penalty to the loss.
- Treat weight-decay exclusions (biases, normalization parameters, embeddings or other groups) as architecture/training choices, not universal laws.
- Check warmup, scheduler type, step count and whether scheduler stepping occurs at the intended cadence.
- For gradient accumulation, verify optimizer and scheduler steps happen at the intended effective batch interval.
- Inspect optimizer state initialization and restoration after resume.

### 3. Measure actual weight updates

When before/after weights are available, compute per tensor/group:

- parameter norm `||θ||₂`;
- update norm `||Δθ||₂`, where `Δθ = θ_after - θ_before`;
- relative update ratio `||Δθ||₂ / max(||θ_before||₂, ε)`;
- cosine similarity between `θ_before` and `θ_after` where meaningful;
- sign/zero change summaries for selected parameter types.

Do not infer the actual update solely from gradient norm and learning rate when adaptive moments, clipping, weight decay, mixed precision or optimizer state affect the step.

### 4. Detect suspicious dynamics

Investigate:

- update ratios that jump sharply across adjacent steps;
- large divergence between parameter groups;
- learning rate not matching the intended schedule;
- unexpected weight decay on frozen or excluded parameters;
- optimizer state missing after checkpoint resume;
- repeated zero updates on intended trainable parameters;
- NaN/Inf in parameters or optimizer state.

Interpret thresholds relative to model family, training stage, parameter scale and batch size. Do not use a fixed threshold as a universal pass/fail criterion.

### 5. Recommend controlled tuning

Offer a minimal experiment plan. Change one primary variable at a time (learning rate, decay, warmup, clipping or optimizer family), preserve the baseline, and compare both task metrics and weight-delta diagnostics.

## Output format

1. Parameter-group inventory.
2. Optimizer and scheduler state summary.
3. Measured update-to-weight ratios, or explicit statement that no before/after snapshot was available.
4. Anomalies and their evidence.
5. Controlled tuning proposal with expected observation and rollback condition.

## Safety and data-integrity rules

- Do not silently change optimizer settings.
- Do not overwrite optimizer state or the only copy of a checkpoint.
- Never claim an optimizer step occurred without confirming the training loop executed it.
- Preserve scheduler and optimizer state when exact training continuation is required.

## Completion criteria

The report must distinguish configured learning rate, gradient information and measured parameter delta. If actual deltas are not observable, label conclusions about weight movement as hypotheses.
