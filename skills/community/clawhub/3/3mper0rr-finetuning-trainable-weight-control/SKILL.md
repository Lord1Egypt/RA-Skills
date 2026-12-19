---
name: finetuning-trainable-weight-control
description: Configure and audit which neural-network weights are trained during full fine-tuning, layer freezing, staged unfreezing, LoRA, or QLoRA. Use when preparing a fine-tuning run or verifying trainable parameter selection.
license: MIT-0
metadata:
  author: 3MPER0RR
  version: 1.0.0
  category: neural-network-training
---

# Fine-Tuning Trainable Weight Control

## Purpose

Define and verify exactly which weights are updated during fine-tuning. This skill focuses on trainable-parameter selection, adapter configuration and preservation of the base model.

## Required inputs

- Base model identifier, exact revision/commit and architecture configuration.
- Fine-tuning method: full, frozen-base, staged unfreezing, LoRA or QLoRA.
- Intended target modules and layers.
- Dataset/task summary, sequence length and effective batch size.
- Precision and quantization configuration.
- Optimizer parameter groups and adapter configuration, if applicable.

## Procedure

### 1. Establish a clean baseline

- Record base model revision, tokenizer revision, config and checkpoint hashes where feasible.
- Load the base model without modifying its source files.
- Record original trainable parameter count and model parameter count.
- Confirm that the model architecture matches the intended fine-tuning method.

### 2. Select the training scope

For full fine-tuning:

- Explicitly enumerate trainable modules and exclusions.
- Verify memory and optimizer-state requirements before launching.

For freezing/unfreezing:

- Record frozen and trainable layers by name.
- Ensure unfreezing schedule is explicit and reproducible.
- Verify newly unfrozen parameters are added to the optimizer if the framework requires it.

For LoRA/QLoRA:

- Verify target-module names against the actual model module tree; never assume one architecture uses another architecture's names.
- Record rank `r`, alpha, dropout, bias mode, task type and scaling convention.
- Confirm adapter parameters are trainable and intended base parameters remain frozen.
- For quantized training, verify the supported quantization and preparation path for the chosen framework; do not imply quantized base weights are being updated unless the method explicitly supports it.

### 3. Audit the trainable set

Report:

- total parameters;
- trainable parameters;
- trainable percentage;
- trainable parameter names/patterns and per-layer counts;
- unexpected trainable base parameters;
- expected adapters or heads that are missing from the trainable set;
- optimizer parameters not in the intended trainable set, and vice versa.

A successful adapter attachment does not prove that the correct target modules were selected.

### 4. Validate before training

- Run a forward pass and finite-loss check.
- Run a backward pass on a small, non-sensitive batch.
- Confirm gradients reach the intended trainable parameters.
- Confirm frozen parameters do not change after a test optimizer step.
- Confirm trainable parameters can change when a valid gradient is present.
- Delete or segregate the test-run artifacts from production checkpoints.

### 5. Preserve provenance

Save the exact base revision, adapter config, trainable parameter map, training config, library versions, dataset fingerprint and random seed. Keep adapters separate from merged exports until separately validated.

## Output format

Return a fine-tuning plan and audit with:

1. Base checkpoint identity.
2. Training method and selected layers/modules.
3. Trainable/frozen parameter counts and percentage.
4. Adapter/quantization configuration where applicable.
5. Preflight test results.
6. Risks, unresolved module-name mappings and resource estimates.
7. Artifacts created and their locations, if any.

## Safety and data-integrity rules

- Never train in place on the only copy of the base checkpoint.
- Do not infer adapter target modules from model family names alone; inspect the loaded module tree.
- Do not launch a long run before the trainable-set and backward preflight checks pass.
- Keep base, adapter and merged artifacts distinguishable.

## Completion criteria

Training may be proposed only after the actual trainable set has been inspected and matches the declared plan. If module enumeration is unavailable, state that the configuration is not yet verified.
