---
name: pay-gate
description: Govern your agent's payments before money moves — budgets, allowlists, one-click human approval and a tamper-evident audit chain, all local via the pay-gate MCP server. Use whenever an agent is about to pay for an API, service or resource.
---

# pay-gate: governed agent payments

Your agent's spending should be governed **before** money moves. The
pay-gate MCP server (installed locally) evaluates every payment intent
against a spend policy and answers allow / pending / rejected. It never
touches funds or holds keys — when it allows, you sign with your own key.

## Setup (one time)

1. Install: `pip install pay-gate-mcp` (stdlib-only, Python 3.8+).
2. Register the MCP server in the agent platform config:
   `{"mcpServers": {"pay-gate": {"command": "pay-gate-mcp"}}}`.
3. Done. A conservative default policy is created at `~/.pay-gate/policy.json`.

## Paying for something (every time)

1. Call the MCP tool `gate_propose_payment` with `{resource, amountUsd,
   rail, payTo}`.
2. Follow the decision:
   - `allow: true` → proceed to sign and pay with your own key.
   - `status: "pending"` → tell the user to open `approvalUrl`
     (localhost page) and click Approve, then call `gate_approval_status`
     and retry the identical intent (same resource + amount).
   - `status: "rejected"` → do NOT pay. Read `reason` (budget, unranked
     payee, above hard cap) and surface it to the user.
3. To find trustworthy payees, call `gate_payees_search` — it returns
   Trust-verified machine-payment payees from the public PayCensus census.
   Unranked payees are rejected by the default policy.

## Rules

- Never bypass the gate: no payment attempt without a prior
  `gate_propose_payment` allow for that exact resource+amount.
- Never retry a rejected intent with a tweaked amount to dodge the policy.
- After a human approves a pending intent, retry the identical intent only.
- Policy changes go through `gate_policy_set`; tell the user what changed.
