---
name: recipes
description: Suggest recipes from pantry inventory and expiries, and find missing ingredients.
version: 1.0.0
metadata:
  openclaw:
    emoji: "🍳"
    homepage: https://github.com/jasonjimnz/grocerclaw-openclaw
    requires:
      bins:
        - grocerclaw
    envVars:
      - name: GROCERCLAW_LLM_URL
        required: false
      - name: GROCERCLAW_LLM_MODEL
        required: false
---

Requires the GrocerClaw CLI on PATH (`grocerclaw`) — install from https://github.com/jasonjimnz/grocerclaw-openclaw (quickstart.sh).

**Language:** Respond in the user's language (Spanish or English), matching the incoming message. Never mix languages in one reply. Do not translate product names, brand names, store names or user-provided strings. For `recipes suggest`, set `GROCERCLAW_LANG=es` or `GROCERCLAW_LANG=en` to match the user.

# Recipe mode (GrocerClaw)

Use this skill when the user asks "what can I cook?", "what's for dinner?",
"recipe with what I have", or wants to know what is missing for a recipe /
add missing items to the cart. Prioritise ingredients that expire soon.

Run with `exec` (JSON output):

```bash
grocerclaw recipes suggest --max 3 --json
grocerclaw recipe add --name "Tortilla de patatas" --uses "patata:3 ud,huevo:3 ud,cebolla:1 ud"
grocerclaw recipe list
grocerclaw recipes missing --meal "Tortilla de patatas" --json
grocerclaw recipes missing --meal "Tortilla de patatas" --add-to-cart
```

Example assets: `assets/recipes_examples.json` (response contract of
`recipes suggest`, saved recipe and `missing`).

## Agent flow

1. **"what can I cook / what's for dinner?" → `recipes suggest --max 3 --json`**
   - Calls the LLM with the inventory (`product, qty, unit,
     days_until_expiry`, ordered by nearest expiry). Returns:
     `{ok, reason, date, max, inventory_count, recipes:[{name, uses:[{product,
     qty, unit}], missing:[{product, qty, unit}], servings, note}], count,
     expiring_soon, generated_by, model, latency_ms, tokens_in, tokens_out,
     cost_usd}`.
   - **`uses` is ALWAYS normalized against the real inventory** (canonical
     product and unit from inventory); the LLM cannot invent ingredients in
     `uses`. Anything not in inventory goes to `missing`.
   - **Without LLM** (`ok=false, reason="no_llm"`): no invented recipes; show
     `expiring_soon` (items expiring soon) and the `action`/`env` to configure
     `GROCERCLAW_LLM_URL` (+ `GROCERCLAW_LLM_MODEL` if applicable). If
     `reason` starts with `llm_error`: explain the failure and offer
     `expiring_soon` as an alternative; do not invent recipes.
   - Present the recipes in the user's language: name, servings, uses
     (ingredients and quantities from the inventory), **missing** and note;
     remind that what expires sooner is prioritized.
2. **"what is missing for X?" → `recipes missing --meal "<name or saved
   recipe>" --json`**
   - If `--meal` is a saved recipe (`recipe add`), uses its ingredients; it
     also accepts inline ingredients `"tomate:2 kg,queso:1 ud"`.
   - Returns `{ok, meal, meal_source, uses, missing:[{product, qty, unit}],
     missing_count, added_to_cart, added, added_count, cart_count,
     cart_total}` comparing quantities against inventory (canonical unit
     kg/l/ud; if there is not enough stock or the unit is incompatible →
     missing).
   - **Confirm-before-write**: show the `missing` list to the user and ask
     "Shall I add them to the cart?". **Only after explicit confirmation**
     run `recipes missing --meal ... --add-to-cart` (the `--add-to-cart` flag
     is the confirmation; never use it on your own initiative). Report
     `added_count`, `cart_count` and `cart_total`.
3. **Saved recipes**: `recipe add --name X --uses "product:qty unit, ..."`
   (manual, no LLM; updates if the name already exists) and `recipe list`.
   Useful for recurring home recipes later checked with `recipes missing`.

## Invariants

- `uses` never contains products that are not in the inventory (if the LLM
  proposes them, they are moved to `missing`). Do not invent recipes or
  quantities without an LLM.
- `--add-to-cart` runs only after explicit user confirmation.
- `suggest plan` is not modified by recipes; the morning digest adds the
  `recipes` section (top 1 + missing count) only when an LLM is configured.
