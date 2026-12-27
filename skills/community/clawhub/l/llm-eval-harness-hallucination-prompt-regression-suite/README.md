# LLM Eval Harness, Hallucination & Prompt-Regression Suite

A zero-dependency, 100% offline evaluation CLI for AI engineers, RAG teams, and agent builders. Score model outputs deterministically, catch ungrounded numeric hallucinations and PII leaks, and block prompt regressions in CI/CD without paying for LLM-as-a-judge API calls.

## Key Features

- **6 Deterministic Evaluation Rules (`EVAL-001` to `EVAL-006`):**
  - Required fact coverage (`must_include`)
  - Forbidden term & PII leakage guard (SSN, Credit Card, custom blocklists)
  - JSON schema & required-key contract verification
  - Context faithfulness & ungrounded numeric hallucination detection
  - Regex & citation format validation
  - Latency & word-count budget gates
- **Prompt Regression CI Gate (`compare-runs`):** Compares baseline vs candidate prompt/model runs and exits with code `2` (`REGRESSION_BLOCKED`) if score drops exceed your threshold or new critical failures appear.
- **Zero External Dependencies:** Pure Python 3.10+ standard library.

## Quick Start

```bash
# 1. Verify installation with 5 isolated self-tests
python3 app.py self-test

# 2. Scaffold a starter evaluation suite
python3 app.py init-suite --out ./eval_workspace

# 3. Run deterministic evaluation
python3 app.py run-eval \
  --suite ./eval_workspace/eval_suite.json \
  --outputs ./eval_workspace/sample_outputs.json \
  --out ./eval_workspace/baseline_report.json \
  --md ./eval_workspace/baseline_report.md
```
