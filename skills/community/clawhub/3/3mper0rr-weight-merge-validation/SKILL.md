---
name: weight-merge-validation
description: Plan and validate LoRA adapter merges, compatible checkpoint interpolation, and weight composition for neural networks. Use when merging adapters into a base model, combining compatible checkpoints, or preparing merged weights for inference or further training.
license: MIT-0
metadata:
  author: 3MPER0RR
  version: 1.0.0
  category: neural-network-training
---

# Weight Merge Validation

## Purpose

Validate compatibility, provenance and numerical integrity before and after composing model weights. This skill treats merging as a controlled transformation, not a cosmetic file operation.

## Supported merge cases

- LoRA/PEFT adapter merge into its exact compatible base model.
- Linear interpolation between checkpoints with identical parameter semantics and compatible tensor shapes.
- Explicitly documented weighted composition where the merge method is mathematically defined for the selected architecture.

Do not merge unrelated architectures, different vocabularies, incompatible tensor layouts or checkpoints with unknown provenance merely because file names look similar.

## Required inputs

- Base model identifier and exact revision/hash.
- Adapter/checkpoint identifiers and their base lineage.
- Merge method and coefficients/scaling values.
- Dtype, quantization state and target output format.
- Model config, tokenizer/processor and tied-weight behavior.
- License and redistribution constraints for all input artifacts.

## Procedure

### 1. Verify lineage and compatibility

- Confirm the adapter's declared base model and revision.
- Compare architecture config, tensor names and shapes.
- Check target modules, rank, alpha and scaling convention for LoRA.
- Verify vocabulary size, embeddings, output head and tied weights.
- Identify quantized inputs and whether dequantization or a supported quantized merge path is required.
- Stop on unresolved incompatibility; do not guess a mapping.

### 2. Define the transformation

For a conventional LoRA update, document the exact convention used by the library. Conceptually, the merged weight is `W_merged = W_base + s * ΔW_adapter`, where `s` is the adapter scaling defined by its configuration. Do not substitute an assumed scale for the implementation's actual convention.

For linear checkpoint interpolation, document `W(α) = (1 - α) W_A + α W_B` and verify that both tensors have identical semantic meaning, shape and compatible training lineage. This formula is not a general-purpose method for combining arbitrary models.

Record every coefficient, adapter ordering, merge tool and version.

### 3. Execute into a new artifact

- Keep all inputs read-only.
- Write output to a new directory.
- Preserve tokenizer, processor and configuration from the correct lineage.
- Record whether adapters remain attached or are merged into base weights.
- Avoid accidental double application of an adapter.

### 4. Validate numerical integrity

- Verify expected tensor count, names, shapes and dtype.
- Check NaN/Inf and tensor norms.
- Compare pre-merge and post-merge parameter counts and expected changes.
- Confirm no unexpected missing or extra tensors.
- Verify tied embeddings and output-head consistency.
- Re-open the saved artifact in a clean model instance.

### 5. Validate behavior

- Run a fixed smoke-test set through the original base+adapter path and merged model.
- Compare logits or outputs within a tolerance appropriate to dtype and backend.
- Run task-specific evaluation, not only a successful load.
- For quantized exports, separately evaluate the quantized artifact because quantization may introduce additional deviation.

### 6. Record provenance and licensing

Record base model, adapter/checkpoint revisions, authorship, licenses, merge coefficients, tool versions, date and output hashes. If any input license or redistribution condition is unclear, flag it before publication.

## Output format

1. Compatibility matrix.
2. Merge method and exact coefficients/scaling.
3. Input and output artifact identities.
4. Numerical validation results.
5. Behavioral parity and task evaluation.
6. Provenance/license record.
7. Explicit pass, fail or inconclusive decision.

## Safety and data-integrity rules

- Never overwrite source weights.
- Never merge with unresolved architecture or lineage mismatches.
- Do not claim behavior parity based only on tensor-level checks.
- Do not publish merged weights until licensing and provenance are checked.

## Completion criteria

A merge is validated only when compatibility, numerical integrity, clean reload and behavioral checks are documented. If any stage is skipped, the artifact must be labeled unverified for that stage.
