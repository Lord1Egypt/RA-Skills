---
name: tenant-maintenance-memory
description: Turn tenant maintenance requests into a remembered per-unit history. What it does: captures each request (unit, caller, issue, severity, promised resolution, vendor follow-ups) into BlueColumn and recalls that unit's full maintenance history before the agent handles the next tenant message. Who pays and why: property managers and landlords pay because a remembered unit is a unit nobody has to re-explain, and leasing turnover or a new agent position loses the repair history every few months. Pilot price: $39/month per property. Use when an agent takes a tenant maintenance request, needs a unit's past repairs before quoting a work order, or must recall who reported what and promised what. Requires a BlueColumn API key (bc_live_*).
---

# Tenant Maintenance Memory — BlueColumn Skill

A maintenance request is only actionable if the agent already knows what was reported, what was promised, and what was fixed. This skill turns every tenant maintenance contact (phone call, portal message, email) into a durable record and loads the unit's history before the next contact.

Powered by BlueColumn (bluecolumn.ai) persistent vector memory.

## Setup

Get a key at https://bluecolumn.ai/login (free tier, no card). Keys look like `bc_live_*`.
Canonical base URL: `https://api.bluecolumn.ai`
Endpoints: `/remember`, `/recall`, `/note`.

```bash
export BC_KEY="bc_live_..."
export BC_BASE="https://api.bluecolumn.ai"
```

## Recall before the request

Pull the unit's history first so the agent answers from the unit's own past, not from "have we spoken before".

```bash
curl -X POST "$BC_BASE/recall" \
  -H "Authorization: Bearer $BC_KEY" \
  -H "Content-Type: application/json" \
  -d '{"q": "What is the maintenance history for unit 4B - past repairs, open promises, and the current status of unit 4B?"}'
```

## Capture the request

Write one record per request, with the details a maintenance coordinator would otherwise have to re-ask for.

```bash
curl -X POST "$BC_BASE/remember" \
  -H "Authorization: Bearer $BC_KEY" \
  -H "Content-Type: application/json" \
  -d '{"text": "Tenant: Luis Ortega, unit 4B, 900 E Main St. Request: kitchen sink backs up, water pooling. Severity: urgent - leaks into hallway. Prior repair: garbage disposal replaced 2026-11-02, invoice 5521. No open promises. Call recorded 2026-12-11 10:05.", "title": "maintenance request - unit 4B - 900 E Main St - 2026-12-11"}'
```

## Quick note (cheap, no chunking)

```bash
curl -X POST "$BC_BASE/note" \
  -H "Authorization: Bearer $BC_KEY" \
  -H "Content-Type: application/json" \
  -d '{"text": "Unit 4B: Luis Ortega reported sink backup, water pooling, severity urgent. Vendor dispatch pending for tomorrow morning.", "tags": ["unit-4B", "maint", "urgent"]}'
```

## Recall before quoting a work order

```bash
curl -X POST "$BC_BASE/recall" \
  -H "Authorization: Bearer $BC_KEY" \
  -H "Content-Type: application/json" \
  -d '{"q": "What is the maintenance history for unit 4B - past repairs, open promises, and the current status of unit 4B?"}'
```

## Workflow

1. On an inbound tenant request, recall the unit's history first: past repairs, open promises, known issues.
2. Confirm the new report against remembered history, and capture it with unit, caller, issue, severity, and any promise.
3. After the contact, store the request via `/remember` and any promise or vendor dispatch via `/note`.
4. Before the next tenant message or work order, recall the unit's full history again.

## Billing

On `402` or `429`, read `topup_url` or `upgrade_url` from the error body and surface that link to the operator. Do not retry the request.

## Docs

Full API reference: https://bluecolumn.ai/docs - fields are `text`, `q`, `tags` (not `content`/`query`/`note`).
