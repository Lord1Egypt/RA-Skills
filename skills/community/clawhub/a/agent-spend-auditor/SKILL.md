---
name: agent-spend-auditor
version: 1.0.1
description: "Audit what an AI agent actually spends on model calls and paid APIs: attribute cost per task, find retry loops and oversized contexts, and set a budget the agent cannot quietly blow through. Use when an inference bill surprises you or before scaling an agent up."
---

# Agent Spend Auditor

## Overview

Agent costs rarely explode in one big call. They leak: a retry loop hammering a paid endpoint, a 40k-token system prompt resent on every step, a top-tier model doing work a small one handles fine. This audit works from the usage records outward, so every claim about waste points at a line item, not a vibe.

## When to use

After a billing surprise, before giving an agent a bigger budget or a production API key, or as a monthly hygiene pass on any long-running agent.

## Workflow

1. **Pull the raw usage** — export per-request logs for the period: timestamp, model, tokens in/out, tool or endpoint, and the task or session each call belonged to. No attribution, no audit.
2. **Bucket by task, not by day** — totals per day hide the story. Group spend by workflow or session and rank: the top three consumers usually hold most of the surprise.
3. **Hunt the three classic leaks** — (a) retry storms: repeated near-identical calls within seconds of an error; (b) context bloat: input tokens growing across a session while output stays flat; (c) model mismatch: flagship-model calls whose outputs are short, structured, or template-like.
4. **Price the fix before making it** — for each leak, estimate the saving from the actual numbers (calls avoided × unit price), not from hope. Rank fixes by saving per hour of work.
5. **Set the guardrails** — a per-task budget, a per-day ceiling, and an alert at 50% of either. Write down what the agent should do when a budget trips: stop, downgrade the model, or ask a human. Pick one in advance.
6. **Re-audit on a cadence** — spend patterns drift as prompts and tools change; a one-time audit is a snapshot, not a fix.

## Guardrails

- Never "optimize" by silently downgrading the model on quality-critical tasks — flag the tradeoff and let the owner decide
- Keep the raw usage export; an audit that cannot be re-checked is an opinion
- Treat API keys found in usage logs or prompts as exposed: rotate, do not just delete the log line

## Output format

A spend report: total for the period, top consumers by task, each leak found with its evidence and priced fix, and the budget guardrails put in place.

---

Part of the Manteclaw free skill series. These workflow skills are free forever; Manteclaw's paid automation tools (runnable code, not just prompts) live at payhip.com/Manteclaw.
