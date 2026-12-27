---
name: evallint-jsonl-dataset-auditor
description: Audit LLM fine-tuning and eval JSONL datasets locally for broken schemas, duplicate prompts, empty completions, token outliers, and PII/API-key leaks.
---

# EvalLint — LLM Prompt & JSONL Fine-Tuning Dataset Auditor

Don't waste fine-tuning dollars or leak user PII into model weights. EvalLint runs a zero-dependency Python 3 validator (`scripts/jsonl_audit.py`) locally on OpenAI-style chat (`messages`) or `prompt`/`completion` `.jsonl` files and computes a **0–100 Dataset Training Readiness Score**.

## When to Use This Skill
- Validating `.jsonl` datasets before OpenAI, Anthropic, Together, Fireworks, or LoRA fine-tuning jobs.
- Checking LLM evaluation suites for duplicate prompts (train/eval leakage) or empty target completions.
- Scrubbing accidental customer emails, SSNs, or API keys before uploading data.

## Workflow
1. Run the deterministic JSONL validator on the dataset file:
   ```bash
   python scripts/jsonl_audit.py <dataset.jsonl> --max-tokens 8192
   ```
2. Review the **0–100 Training Readiness Score**, verdict (`TRAINING_READY`, `CLEAN_DATASET_FIRST`, or `BLOCK_TRAINING_UPLOAD`), `defect_counts`, and `token_stats`.
3. Fix all `CRITICAL` blockers (`invalid_json`, `pii_or_secret_leaks`, broken `messages` schema), deduplicate repeated prompts, and re-run `jsonl_audit.py` until `verdict == TRAINING_READY`.
