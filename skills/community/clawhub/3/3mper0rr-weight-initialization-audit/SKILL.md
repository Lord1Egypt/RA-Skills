---
name: weight-initialization-audit
description: Audit neural-network parameter initialization and pretrained checkpoint loading before training. Use when creating a model from scratch, initializing new heads or modules, diagnosing unstable early training, or verifying that pretrained weights loaded as intended.
license: MIT-0
metadata:
  author: 3MPER0RR
  version: 1.0.0
  category: neural-network-training
---

# Weight Initialization Audit

## Purpose

Inspect how trainable parameters are initialized and whether pretrained parameters were loaded correctly. This skill produces an evidence-based initialization report; it does not claim that a model is safe, optimal, or convergent merely because its tensors pass statistical checks.

## Use this skill when

- Building a network or a new model head from scratch.
- Adding layers, embeddings, projection heads, or task-specific modules to a pretrained model.
- Investigating loss spikes, NaNs, saturated activations, or unstable first updates.
- Verifying `missing_keys`, `unexpected_keys`, tensor shapes, and parameter coverage after loading a checkpoint.

## Required inputs

Collect what is available; mark missing information rather than inventing it:

- Architecture and model configuration.
- Initialization method and relevant configuration values (`initializer_range`, fan-in/fan-out, residual scaling, etc.).
- Checkpoint path or model identifier, if pretrained weights are expected.
- Framework and dtype; device and quantization mode when relevant.
- A record of the model-loading result, including missing and unexpected keys.
- Training objective and whether the model is from-scratch, partially initialized, or fine-tuned.

## Procedure

### 1. Establish the initialization boundary

Classify every parameter group as one of:

- loaded from a pretrained checkpoint;
- newly initialized module or parameter;
- intentionally frozen parameter;
- adapter parameter (for example LoRA);
- non-trainable buffer.

Do not reinitialize a pretrained parameter simply because its distribution differs from a textbook normal distribution. Preserve checkpoint weights unless the user explicitly requests a controlled reinitialization experiment.

### 2. Verify checkpoint loading

- Compare expected parameter names and shapes with the state dictionary.
- Inspect missing and unexpected keys from the loader.
- Determine whether missing keys are intentional (for example a new classification head) or indicate an incomplete/wrong checkpoint.
- Check tied embeddings and output-head weight tying where the architecture expects it.
- Confirm that model configuration, architecture variant, tokenizer and checkpoint belong together.
- Do not silently ignore shape mismatches or load a partial checkpoint as if it were complete.

### 3. Review new-parameter initialization

Evaluate the method against the layer and activation, not as a universal rule:

- Xavier/Glorot is commonly used where variance preservation across fan-in/fan-out is appropriate.
- Kaiming/He is commonly used for ReLU-family activations.
- Orthogonal initialization can be useful for selected recurrent or projection structures.
- Biases are often zero-initialized, but architecture-specific defaults take precedence.
- Transformer families may require architecture-specific initialization ranges, residual scaling, embedding treatment, or special output-head initialization.

For pretrained transformers, read the model's own initialization implementation/configuration before proposing changes. Do not apply a generic initializer to all transformer matrices.

### 4. Collect tensor diagnostics

For each relevant tensor or parameter group, compute where feasible:

- shape, dtype, device and parameter count;
- minimum, maximum, mean and standard deviation;
- L1/L2 norm and RMS value;
- fraction of zeros and non-finite elements;
- selected quantiles and an outlier summary;
- fan-in/fan-out where meaningful for the layer.

Use sampling for very large tensors only when full inspection is too expensive; label results as sampled. Do not assume every trained weight should be Gaussian or centered at zero.

### 5. Assess early-training suitability

Relate observations to activation/gradient evidence when available. Initialization statistics alone cannot establish trainability. Flag unusually large norms, constant tensors, unexpected zeros, NaN/Inf values, and uninitialized modules for investigation.

## Output format

Return:

1. **Model state** — architecture, checkpoint identity, dtype and initialization boundary.
2. **Load integrity** — expected/loaded/missing/unexpected parameter counts and unresolved mismatches.
3. **Initialization map** — parameter groups and methods actually identified.
4. **Tensor diagnostics** — concise table or JSON for flagged groups.
5. **Findings** — evidence, severity (`critical`, `high`, `medium`, `low`, `info`) and likely impact.
6. **Recommended actions** — only changes justified by the evidence; separate recommendations from actions actually executed.
7. **Limitations** — unavailable metadata, sampling, unsupported quantized inspection, or unverified assumptions.

## Safety and data-integrity rules

- Never overwrite the source checkpoint during an audit.
- Save any experiment to a new run directory and record the initialization seed.
- Do not change initialization, architecture or weight tying without explicit authorization.
- Preserve original checkpoint hashes and configuration.
- Treat a statistical anomaly as a signal to investigate, not proof of corruption or malicious modification.

## Completion criteria

The audit is complete only when checkpoint-loading coverage and newly initialized parameter groups are accounted for, or when unresolved items are explicitly listed. A pass on tensor statistics is not a certification of model quality.
