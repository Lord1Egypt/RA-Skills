---
name: flowverdict
description: Audit an n8n workflow JSON offline before import or client handoff. Returns pass/warn/fail with findings for credential leaks, import-breaking defects, silent failures, unauthenticated webhooks, prototype-pollution field paths, HTTP timeout/retry gaps, and a labelled running-cost estimate. Use when a user shares, generates, or is about to import or deliver an n8n workflow.
---

# flowverdict

One command audits one workflow file. Zero dependencies, offline,
nothing leaves the machine.

## Run

```bash
node flowverdict.mjs <workflow.json>            # verdict + findings (JSON)
node flowverdict.mjs <workflow.json> --fix      # + safe auto-fixes in .fixed.json
node flowverdict.mjs <workflow.json> --report   # + client-ready .report.md
```

Exit codes: 0 pass/warn, 1 fail, 2 unreadable input.

## What it checks

- Credential leaks: hardcoded API keys/tokens/private keys, literal
  secret fields. Redaction is not rotation — tell the user to rotate.
- Import-breaking: duplicate node names, connections to missing nodes
  (name- or ID-keyed), nodes without type.
- Silent failures: no error workflow, continue-on-fail without error
  handling, disabled nodes, no trigger.
- Risk: unauthenticated webhooks, prototype-pollution field paths, HTTP nodes without timeout/retry,
  expressions missing the leading "=".
- Cost estimate: scheduled executions/day and /month from the schedule
  trigger, AI/HTTP node counts. Always labelled an estimate.

## Rules for the agent

- A fail verdict is a result, not an error. Report findings plainly.
- Never auto-fix webhook auth, broken connections, or disabled nodes;
  those need human decisions.
- Never paste a leaked secret back into chat; refer to its location.
- MCP: `node mcp-server.mjs` exposes one tool, `check_workflow`.
