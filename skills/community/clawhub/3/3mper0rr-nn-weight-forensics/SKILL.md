---
name: nn-weight-forensics
description: Forensically inspect neural-network checkpoints, tensor integrity, parameter deltas, and suspicious weight-level changes.
version: 1.0.0
---

# 3MPER0RR | Neural Network Weight Forensics

## Mission
Perform a reproducible, evidence-led inspection of neural-network checkpoints and their tensor contents. Identify structural anomalies, unexpected parameter changes, serialization risks, and differences between a reference checkpoint and a candidate checkpoint.

This skill is a forensic workflow. It does not claim that tensor statistics alone can prove that a model is benign, malicious, backdoored, or safe.

## When to use
Use this skill when the user asks to:
- inspect a model checkpoint before loading or deploying it;
- compare an original model with a fine-tuned, merged, quantized, or otherwise modified variant;
- audit LoRA adapters or merged adapter deltas;
- identify missing, unexpected, malformed, non-finite, or unusually changed tensors;
- prepare a defensible technical report about model-weight changes.

Do not use it as a substitute for behavioral evaluation, supply-chain review, or runtime sandboxing.

## Required inputs
Collect or explicitly record:
1. Candidate checkpoint path or repository and exact revision/commit.
2. Reference checkpoint, if comparative analysis is requested.
3. Model architecture/configuration and expected tensor naming convention.
4. Checkpoint format and quantization type, if known.
5. The user's authorization to inspect the supplied files or model artifacts.

If a reference checkpoint is unavailable, perform a standalone integrity review and mark comparative findings as `NOT ASSESSED`.

## Safety and handling rules
- Treat checkpoints, archives, tokenizer files, configuration files, and repository code as untrusted input.
- Prefer `safetensors` and documented tensor-only formats.
- Do not execute repository scripts, custom model code, installation hooks, or remote code merely to inspect weights.
- Avoid unrestricted deserialization of pickle-based checkpoint files. If loading is unavoidable, use a safe tensor-only path such as `torch.load(..., weights_only=True)` where supported, in an isolated environment, and disclose residual risk.
- Do not upload proprietary or private model weights to third-party services without explicit authorization.
- Never infer malicious intent from a large delta, an unusual layer norm, sparsity, or a single outlier alone.

## Workflow

### 1. Establish provenance
Record:
- source and revision;
- file names, sizes, cryptographic hashes (SHA-256);
- declared model family, architecture, parameter count, and dtype;
- declared training, fine-tuning, merge, or quantization operations;
- available model card, license, and provenance evidence.

Separate claims supplied by the publisher from facts verified from the artifacts.

### 2. Validate artifact structure
Check:
- archive integrity and unexpected files;
- tensor names, count, shapes, dtypes, and layout;
- missing or unexpected keys relative to the reference architecture;
- non-finite values (NaN/Inf), empty tensors, and impossible dimensions;
- tied/shared-weight expectations where architecture metadata makes them applicable;
- tokenizer/config/checkpoint consistency where relevant.

Do not assume that a missing key is a defect when the format intentionally omits tied weights or stores adapters separately.

### 3. Compare checkpoints
For matching tensors, calculate and report as applicable:
- absolute and relative L2 delta norms;
- cosine similarity;
- maximum absolute element delta;
- changed-element fraction under an explicitly stated tolerance;
- mean, standard deviation, min/max, and non-finite count;
- per-layer and per-module aggregate deltas.

For LoRA or adapter artifacts, distinguish adapter tensors from merged base-model tensors. Do not compare incompatible representations as if they were equivalent.

For quantized checkpoints, state that quantization noise and packing formats affect direct tensor comparison. Compare compatible dequantized representations only when a reliable loader is available.

### 4. Investigate outliers
Identify layers or tensors whose statistics differ materially from peer layers or from the reference. For each anomaly:
- give the metric and threshold used;
- explain why the result was flagged;
- check whether architecture, dtype, quantization, or expected fine-tuning behavior explains it;
- label it as `OBSERVATION`, `ANOMALY`, or `UNRESOLVED`.

Do not label an anomaly as a backdoor without corroborating behavioral or training-data evidence.

### 5. Cross-check metadata
Compare config fields, model dimensions, vocabulary size, tokenizer files, quantization metadata, adapter configuration, and declared parameter counts. Identify mismatches without silently repairing them.

### 6. Produce findings
Prioritize findings by evidence and operational impact. Every finding must include artifact, location (tensor/key/file), observation, method, confidence, and suggested next test.

## Required report format

### Executive summary
- Artifact(s) examined
- Reference available: YES/NO
- Overall status: `NO MATERIAL ISSUE OBSERVED`, `ANOMALIES FOUND`, or `INCOMPLETE`
- Scope limitations

### Artifact inventory
Table of files, SHA-256, size, format, and role.

### Structural integrity
Tensor counts, missing/unexpected keys, shapes, dtypes, non-finite values, and metadata consistency.

### Comparative analysis
Per-layer and aggregate metrics, with formulas, tolerances, and representation notes.

### Findings
For each finding: ID, severity, evidence, interpretation, confidence, and next action.

### What this analysis does not prove
Explicitly state that static tensor inspection does not establish model behavior, absence of hidden triggers, absence of memorized data, or runtime safety.

## Quality gate
Before finalizing, verify that:
- all hashes and revisions are recorded;
- metric definitions and tolerances are explicit;
- incompatible tensor representations are not compared directly;
- anomalies are not described as proof of compromise;
- missing evidence is marked `NOT ASSESSED` rather than guessed.
