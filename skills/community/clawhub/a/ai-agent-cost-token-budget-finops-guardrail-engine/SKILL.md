---
name: ai-agent-cost-token-budget-finops-guardrail-engine
description: Zero-dependency offline AI agent cost, token-budget, and LLM FinOps guardrail engine using exact Decimal pricing math. Audits multi-agent execution logs against 6 FinOps rules (ACOST-001 to ACOST-006) detecting runaway tool-call loops, uncached system prompts, context-window bloat, oversized max_tokens, and missing budget caps, and calculates exact per-model USD spend and savings opportunities with Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# AI Agent Cost, Token-Budget & FinOps Guardrail Engine

A production-grade, 100% offline, zero-dependency FinOps auditor for AI agent builders, LLM platform teams, and SaaS founders. Uses exact `decimal.Decimal` pricing math to audit multi-agent execution logs (`JSON` / `JSONL`), catch runaway tool-call retry loops, measure prompt-caching savings, and enforce hard per-run and daily USD token budgets before an agent silently drains your API bill.

## When to Use This Skill

- Before deploying autonomous multi-agent loops, coding agents, or customer-facing RAG chatbots to production.
- When analyzing LLM spend spikes across OpenAI, Anthropic, Gemini, DeepSeek, or Groq models.
- As a deterministic CI/CD FinOps guardrail gate verifying token budgets and loop ceilings.

## Agent FinOps Rule Matrix (ACOST-001 to ACOST-006)

| Rule ID | Check Name | Severity | What It Detects |
| :--- | :--- | :--- | :--- |
| `ACOST-001` | Per-Run USD Budget Breach | Critical | Total agent run cost exceeds the configured `max_run_cost_usd` ceiling. |
| `ACOST-002` | Runaway Tool-Call Loop | Critical | Single agent run executes more than `max_steps` turns or repeats the same tool call `>= 4` consecutive times. |
| `ACOST-003` | Context-Window Bloat | High | Input prompt tokens exceed `max_input_tokens_per_step` (e.g., `32,000+` tokens) without compaction or summarization. |
| `ACOST-004` | Uncached Repeated System Prompt | High | Multi-turn runs (`>= 4` turns) with `0` cached input tokens, missing 50%–90% prompt-caching savings. |
| `ACOST-005` | Premium Model Used for Trivial Turns | Medium | High-cost frontier model used on short `< 150` output-token classification/routing steps where a Flash/Mini tier saves `> 80%`. |
| `ACOST-006` | Missing Hard Token / Step Guardrails | Medium | Policy lacks explicit `max_run_cost_usd`, `max_steps`, or `max_output_tokens` caps. |

## CLI Usage

### 1. Scaffold Demo Agent Logs & FinOps Budget Policy
```bash
python3 app.py init-demo --out ./agent_finops
```

### 2. Audit Agent Run Logs Against FinOps Guardrails
```bash
python3 app.py audit-runs \
  --logs ./agent_finops/agent_runs.json \
  --policy ./agent_finops/budget_policy.json \
  --out ./agent_finops/finops_report.json \
  --md ./agent_finops/finops_report.md
```

### 3. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Local Accounting:** Never connects to LLM APIs, never reads `.env` or API keys, and processes run logs strictly locally.
- **Symlink & Path Guard:** Rejects symlinked input files before reading.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
