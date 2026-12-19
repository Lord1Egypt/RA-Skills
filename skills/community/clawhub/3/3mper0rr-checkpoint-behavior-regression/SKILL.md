---
name: checkpoint-behavior-regression
description: Compare neural-network checkpoints for behavioral regressions, capability changes, drift, and fine-tuning side effects.
version: 1.0.0
---

# 3MPER0RR | Checkpoint Behavior Regression

## Mission
Compare a reference neural-network checkpoint with a candidate checkpoint to identify behavioral regressions, improvements, distribution drift, and side effects introduced by fine-tuning, adapter merging, pruning, quantization, or other model transformations.

This skill complements weight forensics: weight differences describe parameter changes; this skill evaluates observed behavior under controlled tests.

## When to use
Use when the user asks to:
- compare base and fine-tuned checkpoints;
- evaluate a LoRA merge or model conversion;
- detect capability regressions after training or quantization;
- compare model versions before release;
- prepare a model card evaluation summary.

## Required inputs
1. Reference and candidate checkpoint with exact revisions/hashes.
2. Compatible tokenizer, preprocessing, and inference configuration.
3. Evaluation datasets or a documented test suite.
4. Task-specific metrics and acceptable regression thresholds.
5. Hardware/precision/runtime details.

If tokenizers or preprocessing differ, identify the mismatch before interpreting the comparison.

## Evaluation integrity rules
- Use the same test split and inference conditions for both checkpoints wherever possible.
- Do not tune the candidate on the final holdout set.
- Keep benchmark prompts and labels versioned.
- Do not combine refusal, safety, accuracy, and general utility into a single score without a defined rationale.
- Avoid cherry-picking only tasks where the candidate improved.
- Do not claim universal superiority from a narrow benchmark.

## Workflow

### 1. Freeze both artifacts
Record model identifiers, revisions, file hashes, architecture, tokenizer, config, adapter/merge details, quantization, and runtime versions.

### 2. Define the evaluation matrix
Choose representative tasks and datasets. For each, define metric, sample count, split, scoring method, and minimum meaningful change. Include both core tasks and known failure-sensitive tasks.

For language models, separate dimensions such as task correctness, instruction following, refusal behavior, formatting, factuality, and tool-use behavior when applicable. For vision or other models, use task-specific metrics rather than importing LLM measures.

### 3. Establish paired inference conditions
Control prompt/template, decoding parameters, context length, preprocessing, input order, random seed where supported, precision, and batch behavior. For stochastic outputs, use repeated trials and report variation.

### 4. Run paired tests
Evaluate both checkpoints on identical examples. Preserve per-example results so that aggregate scores can be traced to individual regressions and improvements.

Record:
- reference score;
- candidate score;
- absolute and relative delta;
- paired win/loss/tie counts where meaningful;
- confidence intervals or bootstrap uncertainty;
- per-class, per-domain, or per-category changes.

### 5. Analyze regressions
For each material regression, inspect representative examples and classify the likely cause as confirmed, plausible, or unknown. Consider preprocessing mismatch, tokenizer mismatch, evaluation noise, quantization, overfitting, catastrophic forgetting, label errors, and task distribution shift.

Do not attribute causality to fine-tuning or quantization without evidence.

### 6. Analyze trade-offs
Report improvements and regressions side by side. For LLM refusal evaluation, distinguish benign refusal rate from harmful-request refusal performance; never optimize only for fewer refusals. For classifiers, report precision/recall and calibration alongside accuracy where appropriate.

### 7. Apply release gates
Compare results with pre-declared acceptance thresholds. Possible outcomes:
- `PASS` — no material regression under tested gates;
- `PASS WITH TRADE-OFFS` — improvements and regressions require documented acceptance;
- `FAIL` — one or more release gates were breached;
- `INCONCLUSIVE` — test coverage or statistical power is insufficient.

### 8. Produce a release note
Summarize what changed, which tests were run, what improved, what regressed, and what remains unknown. Preserve enough detail for a future version-to-version comparison.

## Required report format
- Artifact identity and lineage.
- Evaluation matrix and thresholds.
- Controlled inference configuration.
- Paired aggregate metrics.
- Per-task and per-category deltas.
- Material regressions and example evidence.
- Trade-offs and uncertainty.
- Release-gate outcome.
- Untested capabilities and residual risk.

## Quality gate
- Both models use comparable inference conditions.
- Evaluation data is not used for tuning.
- Regressions and improvements are both reported.
- Statistical uncertainty is visible.
- Release conclusions are restricted to the tested tasks and distributions.
