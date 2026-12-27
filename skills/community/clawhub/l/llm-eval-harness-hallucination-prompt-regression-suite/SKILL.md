---
name: llm-eval-harness-hallucination-prompt-regression-suite
description: Zero-dependency offline LLM evaluation harness, hallucination detector, and prompt-regression CI suite. Audits model outputs against deterministic faithfulness, JSON schema, regex, PII/policy, and latency-budget rules (EVAL-001 to EVAL-006), computes a 0-100 Eval Score, diffs baseline vs candidate prompt runs, and blocks prompt regressions in CI.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# LLM Eval Harness, Hallucination & Prompt-Regression Suite

A production-grade, 100% offline, zero-dependency evaluation framework for AI engineers and agent builders. It scores LLM and RAG outputs deterministically without paying for LLM-as-a-judge API calls, flags ungrounded hallucinations against source context, and blocks prompt regressions in CI/CD pipelines.

## When to Use This Skill

- Before merging changes to system prompts, RAG chunking, retrieval prompts, or model versions.
- When building a deterministic CI quality gate for structured JSON outputs, citations, and safety refusals.
- When comparing a baseline prompt/model run against a candidate run to catch silent accuracy drops or hallucination spikes.

## Evaluation Rule Matrix (EVAL-001 to EVAL-006)

| Rule ID | Check Name | Severity | What It Verifies |
| :--- | :--- | :--- | :--- |
| `EVAL-001` | Required Facts Coverage | High | Ensures all `must_include` facts/terms appear in the model output (case-insensitive). |
| `EVAL-002` | Forbidden Content & PII Guard | Critical | Fails if any `must_not_include` string or raw PII pattern (SSN, credit card, email leak when forbidden) appears. |
| `EVAL-003` | JSON Schema & Key Contract | High | When `expect_json: true`, parses JSON (including fenced JSON blocks) and verifies all `required_keys`. |
| `EVAL-004` | Context Faithfulness & Hallucination Check | Critical | Extracts numeric claims and key terms from output when `context` is provided; flags numbers not grounded in `context` and low lexical grounding overlap. |
| `EVAL-005` | Regex & Citation Format Gate | Medium | Validates output against optional `regex_patterns` (e.g., citation markers like `\[S\d+\]`). |
| `EVAL-006` | Latency & Token Budget Gate | Medium | Enforces `max_latency_ms` and `max_words` ceilings so prompt edits do not silently blow latency or cost budgets. |

## Deterministic Scoring & Verdicts

- Each test case starts at `100` points and deducts weighted penalties per failed rule (`Critical: -45`, `High: -25`, `Medium: -15`), clamped to `[0, 100]`.
- **Overall Suite Score (`0-100`):** Mean across all test cases.
- **Suite Verdicts:**
  - `PASS`: Overall score >= `85.0` and `0` critical failures (`EVAL-002` / `EVAL-004`).
  - `WARN`: Overall score between `70.0` and `84.9` with `0` critical failures.
  - `FAIL`: Overall score < `70.0` or any critical failure detected.
- **Regression Gate (`compare-runs`):**
  - `NO_REGRESSION`: Candidate score drop <= `--max-drop` (default `5.0`) and no new critical hallucination/policy failures.
  - `REGRESSION_BLOCKED`: Candidate score dropped by more than `--max-drop` OR introduced new critical failures (returns exit code `2` for CI blocking).

## CLI Usage

### 1. Scaffold a Starter Eval Suite
```bash
python3 app.py init-suite --out ./eval_workspace
```

### 2. Run Deterministic Evaluation
```bash
python3 app.py run-eval \
  --suite ./eval_workspace/eval_suite.json \
  --outputs ./eval_workspace/sample_outputs.json \
  --out ./eval_workspace/baseline_report.json \
  --md ./eval_workspace/baseline_report.md
```

### 3. Compare Baseline vs Candidate Prompt Run (CI Regression Gate)
```bash
python3 app.py compare-runs \
  --baseline ./eval_workspace/baseline_report.json \
  --candidate ./eval_workspace/candidate_report.json \
  --max-drop 5.0 \
  --out ./eval_workspace/regression_diff.md
```

### 4. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Local Execution:** Zero external HTTP/network calls, zero API keys, and zero telemetry. All evaluations run locally using Python's standard library.
- **No Secret Harvesting:** Never reads `.env`, SSH keys, or credential stores. Rejects symlinked input/output targets outside the resolved working path.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind on disk.
