---
name: restaurant-order-voice-memory
description: Give a restaurant phone-order agent persistent memory of every caller's usual order, allergies, and modifiers so repeat guests never have to repeat themselves. Independent restaurants and phone-answering services pay for it because a remembered regular is a retained regular, and staff turnover wipes out order knowledge every few months. Pilot price: $49/month per location. Use when an agent answers restaurant phone orders, takes repeat calls from regulars, or needs to recall a caller's past order, allergy, or delivery preference before quoting a total. Requires a BlueColumn API key (bc_live_*).
---

# Restaurant Order Voice Memory — BlueColumn Skill

A phone-order agent that remembers the caller. Store the order, recall it on the next call, and quote the regular's usual before they finish the sentence. Powered by BlueColumn (bluecolumn.ai) persistent vector memory.

## Setup
Get a key at https://bluecolumn.ai/login (free tier, no card). Keys look like `bc_live_*`. Base URL: `https://api.bluecolumn.ai`

## Store an order after the call
```bash
curl -X POST https://api.bluecolumn.ai/remember \
  -H "Authorization: Bearer <key>" \
  -H "Content-Type: application/json" \
  -d '{"text": "Caller: Maria (555-0142). Usual: 1 large pepperoni, extra cheese, no olives. Allergy: shellfish. Pickup, pays cash. Last order 2026-12-05.", "title": "order - Maria - 2026-12-05"}'
```

## Quick note mid-shift
```bash
curl -X POST https://api.bluecolumn.ai/note \
  -H "Authorization: Bearer <key>" \
  -H "Content-Type: application/json" \
  -d '{"text": "Caller 555-0177 asked to add garlic knots to her usual from now on.", "tags": ["restaurant-order", "regular"]}'
```

## Recall before quoting
```bash
curl -X POST https://api.bluecolumn.ai/recall \
  -H "Authorization: Bearer <key>" \
  -H "Content-Type: application/json" \
  -d '{"q": "What is the usual order, allergy, and pickup preference for caller 555-0142?"}'
```

## Workflow
1. On inbound call, capture the caller ID or name.
2. Recall first: `What is the usual order, allergy, and pickup preference for <caller>?`
3. Confirm the remembered order and read back the allergy line verbatim before quoting a total.
4. After the call, store the order and any change via `/remember`.

## Billing
On `402` or `429`, read `topup_url` or `upgrade_url` from the error body and surface that link to the operator. Do not retry the request.

## Docs
Full API reference: https://bluecolumn.ai/docs — fields are `text`, `q`, `tags` (not `content`/`query`/`note`).