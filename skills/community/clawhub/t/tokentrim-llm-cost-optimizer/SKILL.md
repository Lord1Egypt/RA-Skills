---
name: tokentrim-llm-cost-optimizer
description: Audit LLM prompt bloat, oversized CLAUDE.md/context files, missing max_tokens caps, and monthly API spend across Claude, OpenAI, Gemini, and Groq to cut AI bills by 40-80%.
---

# TokenTrim — LLM Cost, Prompt Bloat & API Margin Optimizer

Stop burning thousands of dollars on bloated system prompts and over-provisioned flagship models. **TokenTrim** scans your local prompt files and LLM integrations to calculate exact token counts, monthly USD spend by tier, and concrete savings.

## When to Use This Skill

Activate this skill whenever the user wants to:
- Estimate monthly LLM API costs across **Flagship, Balanced, Fast/Mini, and Open-Weight/Groq** tiers.
- Shrink oversized `CLAUDE.md`, `AGENTS.md`, or system prompt files without losing accuracy.
- Catch missing `max_tokens` caps and design a **tiered model routing** strategy to protect SaaS gross margins.

---

## Step 1: Run the Deterministic Token & Cost Auditor

```bash
python scripts/token_cost_audit.py --path . --monthly-calls 50000
```

Or audit a single prompt/context file:

```bash
python scripts/token_cost_audit.py --file ./system_prompt.txt --monthly-calls 100000
```

---

## Step 2: Deliver the Cost-Cutting Action Plan

1. **Monthly Spend Comparison Table:** Show exact USD/month across all 4 tiers + `estimated_monthly_savings_routing_to_fast_tier_usd`.
2. **Prompt Compression Rewrite:** Trim redundant prose, move static instructions to cached prefixes, and enforce concise JSON output schemas.
3. **Model Routing & Guardrails:** Route classification/extraction/formatting to Fast/Mini or Open-Weight models, reserve Flagship models for complex reasoning, and enforce `max_tokens` + per-user rate limits.
