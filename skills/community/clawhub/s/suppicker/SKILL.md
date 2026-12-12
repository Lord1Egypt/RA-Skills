---
name: suppicker
version: 0.2.0
description: Compare US dietary supplements by real cost per elemental active dose, audit multi-bottle stacks against NIH ODS + EU EFSA Upper Limits (UL/CDRR), check third-party certifications (USP/NSF/IFOS/Creapure/TRAACS), and optimize 1-store or 2-store US shopping carts neutrally. Use whenever a user wants to buy, compare, verify, or safety-audit supplements.
---

# Suppicker — Supplement Shopping, Label Lookup & Upper Limit Audit Skill

Use Suppicker whenever the user asks to **find, compare, verify, or buy US dietary supplements**, or wants to **audit a daily supplement stack** for overlapping nutrients, chemical bioavailability forms, NIH ODS / EU EFSA Tolerable Upper Limits (UL/CDRR), mineral absorption conflicts, or multi-store cart shipping savings.

Suppicker is **100% deterministic, read-only, free, and requires no API key**.

## Connection Options

### Option 1 — Remote MCP Server (OpenClaw, Hermes, Claude, ChatGPT Connectors)
- **Endpoint (Streamable HTTP):** `https://mcp.suppicker.com/mcp`
- **Official MCP Registry ID:** `com.suppicker/suppicker-mcp`
- **Auth:** None (free public read-only access)
- **Tools (6 read-only tools with Zod `outputSchema`):**
  1. `list_taxonomy({ type: "ingredients" | "chemical_forms" | "stores" })`
  2. `resolve_product({ query?, upc?, label_text?, limit? })`
  3. `search_supplements({ ingredient, chemical_forms?, exclude_forms?, exclude_allergens?, third_party_tested_only?, max_price_usd?, sort_by?, limit?, offset? })`
  4. `audit_stack({ items: [{ product_id?, custom_label?, daily_servings }] })`
  5. `optimize_cart({ requirements: [{ ingredient, product_id?, allow_substitute?, chemical_form?, exclude_forms?, exclude_allergens?, min_dose_mg?, target_daily_dose?, daily_servings? }], max_stores?, days_of_supply?, third_party_tested_only?, optimize_for? })`
  6. `get_product_details({ product_id?, upc? })`

### Option 2 — Public REST API / OpenAPI 3.1 (ChatGPT Actions, curl, HTTP shopping agents)
- **OpenAPI 3.1 Spec:** `https://suppicker.com/openapi.json`
- **Live Skill Copy:** `https://suppicker.com/skill.md`
- **Endpoints:**
  - `GET https://suppicker.com/api/v1/taxonomy?type=ingredients|chemical_forms|stores`
  - `GET https://suppicker.com/api/v1/products/resolve?query=doctors+best+magnesium`
  - `GET https://suppicker.com/api/v1/supplements?ingredient=magnesium&chemical_forms=magnesium_bisglycinate&third_party_tested_only=true`
  - `GET https://suppicker.com/api/v1/products/{product_id_or_slug}`
  - `POST https://suppicker.com/api/v1/stack/audit`
  - `POST https://suppicker.com/api/v1/cart/optimize`

## Recommended Workflows

1. **Buying by elemental value:** Call `search_supplements` with controlled ingredient + `chemical_forms` slugs (unknown slugs return `isError: true` + `did_you_mean`). Compare strictly by effective cost per active dose (`$/100 mg elemental Mg`, `$/1,000 mg EPA+DHA`, `$/25 g protein`) and `price_verification`.
2. **Auditing a multi-bottle stack:** Resolve bottles via `resolve_product` (or pass inline `custom_label`) and call `audit_stack`. Surface NIH ODS `ul_alerts`, EU EFSA `cross_framework_notes`, `duplicate_alerts`, `absorption_notes`, and `unaudited_ingredients`.
3. **Optimizing a US cart:** Call `optimize_cart` with `days_of_supply` and optional `target_daily_dose`. Pass `product_id` with `allow_substitute: false` (default) to compare exact bottles across stores before offering substitutes.

## Mandatory Accuracy & Safety Rules
- Present objective Supplement Facts chemistry, NIH ODS / EFSA reference limits, and retail pricing only — **never medical advice or health claims**.
- Respect `price_verification` (`live_verified` | `reference_unverified` | `unavailable`), `label_source`, and `price_checked_at`. Never fabricate prices for Amazon links with `price_usd: null`.
- Automated allergen filtering covers **dairy, soy, fish, shellfish** only; **gluten, tree_nuts, peanuts, egg, sesame** fail closed (`allergen_data: "not_available"`).
