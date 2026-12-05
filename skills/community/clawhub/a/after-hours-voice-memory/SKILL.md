---
name: after-hours-voice-memory
description: Give AI agents memory for after-hours home-service calls. It captures every inbound after-hours call (caller, address, equipment, prior service, dispatch note) into BlueColumn and recalls that history before the agent answers the next call. Use when an agent runs an after-hours or overflow answering line for HVAC, plumbing, electrical, or garage-door operators; when a dispatcher needs the last service ticket for a caller in one lookup; when the owner wants proof of who called and what was promised at 2am. Pilots pay $79/mo because one missed repeat caller costs more than a month of the service. Requires a BlueColumn API key (bc_live_*).
---

# After-Hours Voice Memory — BlueColumn Skill

A memory layer for after-hours home-service answering lines. Every call becomes a durable record; every new call starts with the caller's history already loaded.

Powered by BlueColumn (bluecolumn.ai) persistent vector memory.

## Setup

Get a key at https://bluecolumn.ai/login (free tier, no card). Keys look like `bc_live_*`.
Canonical base URL: `https://api.bluecolumn.ai`

```bash
export BC_KEY="bc_live_..."
export BC_BASE="https://api.bluecolumn.ai"
```

## Capture the call

Write one record per call, with the details a dispatcher would otherwise re-ask for.

```bash
curl -X POST "$BC_BASE/remember" \
  -H "Authorization: Bearer $BC_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "After-hours call 2026-12-04 02:14. Caller: Dana Ruiz, 4417 Larkspur Dr. Reported: upstairs AC blowing warm, house 78F. Prior service: condenser replaced 2025-08 by same company, invoice 8841. System: Trane XR14, 2019. Caller asked for first available tech and a price range. Promised: callback by 07:00 with arrival window. Dispatch note: probable capacitor, add to morning route.",
    "title": "after-hours call - Dana Ruiz - 2026-12-04"
  }'
```

## Quick note (cheap, no chunking)

```bash
curl -X POST "$BC_BASE/note" \
  -H "Authorization: Bearer $BC_KEY" \
  -H "Content-Type: application/json" \
  -d '{"text": "Promised Dana Ruiz a callback by 07:00 with an arrival window.", "tags": ["after-hours", "promise", "hvac"]}'
```

## Recall before answering

```bash
curl -X POST "$BC_BASE/recall" \
  -H "Authorization: Bearer $BC_KEY" \
  -H "Content-Type: application/json" \
  -d '{"q": "What is the service history and last promise for caller Dana Ruiz at 4417 Larkspur Dr?"}'
```

## Workflow

1. On inbound caller ID, recall first: name, address, system, last ticket, open promises.
2. Open the call with the history you already have, not with "have we spoken before".
3. After hangup, store the call record via `/remember` and any promise via `/note`.
4. Before shift change, recall open promises so nothing promised at 2am dies at 7am.

## Billing

On `402` or `429`, read `topup_url` or `upgrade_url` from the error body and surface that link to the operator. Do not retry the request.

## Docs

Full API reference: https://bluecolumn.ai/docs — fields are `text`, `q`, `tags` (not `content`/`query`/`note`).