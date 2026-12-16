---
name: fodda-start
description: "Start here for Fodda. Maps your job (cited research, a brand or category read, earnings signals, expert opinions, recurring watches, pitch pressure-tests) to the right Fodda skill, and connects the Fodda MCP first if its tools are missing."
version: 1.0.1
author: fodda-ai
license: MIT
tags: [market-intelligence, expert-intelligence, router, market-research]
metadata:
  author: Fodda
  category: market-intelligence
  harnesses:
    - openclaw
    - hermes-agent
    - claude
    - agentskills.io
  requires_tools:
    - get_capabilities
  openclaw:
    primaryEnv: FODDA_API_KEY
---

# Fodda Start

The entry point for every Fodda skill. Read the table, pick the row that matches the job, then
load that skill. If nothing fits, say so and ask one clarifying question.

## Step 0: Connect Fodda first

If the Fodda tools are not available in this session, connect the hosted MCP server
`https://mcp.fodda.ai/mcp` (OAuth 2.1). Discovery card: `https://www.fodda.ai/.well-known/mcp.json`.
For shell or sandbox agents with no MCP, use the REST reference in `references/fodda-api.md`.

Once connected, `get_capabilities` lists what Fodda covers. It is free and makes no billable call.

## Zero-Key First Call

No `FODDA_API_KEY` is required to install or explore Fodda: run free discovery (`GET /v1/capabilities` or `GET /v1/human-agents`, or `get_capabilities` via MCP) without a key. On a `402` from a paid call, surface the `human_bridge` link directly to the user without retrying.

## Step 1: Route the job

| If the user wants to... | Use |
|---|---|
| Commission an autonomous, cited editorial research report on a bounded question | `/fodda-deep-research` |
| Get a quick, cited answer to one focused question, graph-only | `/fodda-topic-brief` |
| Profile one brand: footprint, co-occurring brands, lifecycle | `/fodda-brand-intelligence` |
| Understand a whole category or field with several players | `/fodda-competitive-landscape-brief` |
| See where a public company's management narrative diverges from analyst pressure | `/fodda-earnings-divergence-read` |
| Get broad market, consumer, or competitive evidence with citations | `/fodda-market-intelligence` |
| Run a recurring daily or weekly watch on brands, competitors, or categories | `/fodda-market-signal-monitor` |
| Run a recurring category radar that reports what is moving and what is fading | `/fodda-category-trend-watch` |
| Ask what a named expert or role persona would say about a question | `/fodda-synthetic-consultant` |
| Find and compare the right living experts for a strategic challenge | `/fodda-expert-consultation` |
| Commission a named expert's packaged deliverable (account and credits required) | `/fodda-commission-expert-deliverable` |
| Red-team a client brief, competitor page, or draft strategy before it ships | `/fodda-pitch-prep` |
| Find where Fodda would add value in a codebase, offline, with no Fodda calls | `/fodda-fit-discovery` |

## Step 2: Hand off

- Load the chosen skill and follow its steps, budget note, and definition of done.
- If two rows fit, use the narrower one: one brand before a category, one question before a
  report, one expert before the whole roster.
- Escalate only when the requester asks for more depth. Do not start with the most expensive skill.

## Rules that apply to every skill

- **Named attribution.** Cite the named expert graph, publisher, or filing. Never write "the Fodda graph."
- **Living experts.** Never put direct quotes in quotation marks for a living Human Agent. Attribute
  their view to querying their Human Agent through Fodda.
- **Stop on payment or quota errors.** On HTTP `402`, `403`, or `429`, stop without retrying. Relay the
  message from the response and point the user to `https://www.fodda.ai/pricing`.
- **Pricing comes from the source.** Read the exact price from the live `402` response or the
  published pricing page. Do not estimate prices from memory.
