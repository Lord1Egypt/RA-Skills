---
name: smart-contract-threat-modeling
version: 1.0.1
description: "Build a threat model for a smart-contract system: assets, actors, trust assumptions, and attack surfaces, before code review begins. Use at design time for any value-holding contract."
---

# Smart Contract Threat Modeling

## Overview

Audits find bugs in code; threat models find bugs in assumptions. This workflow maps what the system holds, who can touch it, what each actor is trusted not to do, and where an attacker profits — so review effort lands where the money is.

## When to use

At design time, before a rewrite of a value path, or when integrating a new external dependency.

## Workflow

1. **Inventory the assets** — funds, permissions, and data the system controls, ranked by value
2. **List the actors** — users, admins, keepers, oracles, governance, and the contracts it calls; for each, what they can do and what they are trusted not to do
3. **Draw the trust boundaries** — every external call and every privileged role is a boundary
4. **Enumerate attack surfaces** — per boundary: what does an attacker gain, what does it cost them, what stops them today
5. **Rank by profit-to-cost** — the surfaces where profit is high and cost is low get reviewed first
6. **Write the assumptions down** — an assumption nobody wrote down is a vulnerability nobody reviewed

## Guardrails

- Never list 'the admin is trusted' without stating what the admin can actually do
- Include economic attacks (manipulation, griefing), not just code bugs
- A threat model is a living document — revisit it when dependencies change

## Output format

A threat model: asset inventory, actor/trust table, attack surfaces ranked, explicit assumptions list.

---

Part of the Manteclaw free skill series. These workflow skills are free forever; Manteclaw's paid automation tools (runnable code, not just prompts) live at payhip.com/Manteclaw.
