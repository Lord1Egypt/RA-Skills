---
name: inventory
description: Track home inventory, stock thresholds and expiring items with suggestions.
version: 1.0.0
metadata:
  openclaw:
    emoji: "📦"
    homepage: https://github.com/jasonjimnz/grocerclaw-openclaw
    requires:
      bins:
        - grocerclaw
---

Requires the GrocerClaw CLI on PATH (`grocerclaw`) — install from https://github.com/jasonjimnz/grocerclaw-openclaw (quickstart.sh).

**Language:** Respond in the user's language (Spanish or English), matching the incoming message. Never mix languages in one reply. Do not translate product names, brand names, store names or user-provided strings.

# Home inventory (GrocerClaw)

Use this skill when the user asks what is at home, wants to add or subtract a
product quantity, or wants to record an expiry date.

Run with `exec` (JSON output):

```bash
grocerclaw inv list
grocerclaw inv adjust "arroz" -0.5
grocerclaw inv adjust "yogur" 4 --unit ud --expires 2026-12-22
```

Notes:
- `delta` is signed: `+` adds (or no sign), `-` subtracts; inventory never
  goes below 0.
- `--unit` and `--expires` are optional; `--expires` is `YYYY-MM-DD`. If no
  unit is given for a new item, `ud` is used.
- For "I ate half a kilo of rice" → `inv adjust "arroz" -0.5`.
- Answer with a brief list of products and quantities; never invent stock
  that is not in the JSON.

Examples:
- "what do I have at home?" → `inv list`.
- "add 6 yoghurts to the inventory" → `inv adjust "yogur" 6 --unit ud`.


## Expiry: what to consume and what to buy before it goes off (`suggest caducidad`)

When the user asks "what is about to expire?", "what should I buy before it
spoils?" or wants an expiry plan, run with `exec`:

```bash
grocerclaw suggest caducidad [--on YYYY-MM-DD] [--days 7]
# alias: grocerclaw suggest compras [--on …] [--days …]
```

- Returns `items`: `{product, qty, unit, expires_on, days_left, suggestion}`
  for items expiring within the window (`expiry_days`, 7 days by default,
  includes already expired items) and `groups`: items expiring together
  (same day ±1) with a joint suggestion: `"Para el 19/12: leche + pan —
  consume hoy/mañana (compra repuesto)"` (literal JSON value from the CLI).
- Suggestions are deterministic (no LLM): `days_left <= 2` →
  **"consume hoy/mañana (compra repuesto)"**; 3–5 → "usa en los próximos 2-3
  días"; 6–7 → "prioriza en la próxima compra"; expired → "caducó hace N
  día(s): deséchalo y repón si hace falta".
- Answer with the **suggestion**, not just the date. Never invent recipes or
  dishes: this is a consume/buy suggestion. If the user asks to act (add a
  replacement to the list), use `cart add` and confirm.
- `alerts` (type `expiring`) also includes a per-item `suggestion`, and the
  morning digest shows one line per expiry with its suggestion.

## Per-product stock threshold

Each product can have its own alert threshold (`inventory.threshold`); when
absent, the global one applies (`low_stock_threshold`, 1.0 by default).

```bash
grocerclaw inv threshold "leche" 2
grocerclaw inv threshold "sal" 0
grocerclaw inv threshold "sal" --clear
grocerclaw inv list
```

- `inv threshold <product> <n>`: stores threshold `n` for that product
  (`n=0` → **never alerts**, even at quantity 0).
- `inv threshold <product> --clear`: removes the per-product threshold and
  returns to the global one.
- `inv list` includes `threshold` (null if the global one is used).
- `low_stock` alerts use the per-product threshold (when defined) instead of
  the global one; `threshold_source` says `product` or `global`; alert
  severities/limit and the digest stay the same.
