---
name: flyers
description: Scan flyer photos or PDFs into promos and integrate deals into plans.
version: 1.0.0
metadata:
  openclaw:
    emoji: "📖"
    homepage: https://github.com/jasonjimnz/grocerclaw-openclaw
    requires:
      bins:
        - grocerclaw
---

Requires the GrocerClaw CLI on PATH (`grocerclaw`) — install from https://github.com/jasonjimnz/grocerclaw-openclaw (quickstart.sh).

**Language:** Respond in the user's language (Spanish or English), matching the incoming message. Never mix languages in one reply. Do not translate product names, brand names, store names or user-provided strings. For `flyer add`, set `GROCERCLAW_LANG=es` or `GROCERCLAW_LANG=en` to match the user.

# Flyers and promos (GrocerClaw)

Use this skill when the user sends a **photo or PDF of a supermarket flyer**
over Telegram or asks to scan/check promos. Flyer products may **not be
available** at the store: **the not-verified note always goes in** any answer
quoting a flyer price (`promo de folleto — disponibilidad no verificada en
tienda`).

Run with `exec` (JSON output):

```bash
grocerclaw flyer add "<photo_path.jpg|png>"
grocerclaw flyer add "<file.pdf>"
grocerclaw flyer add --manual --store "Mercadona" \
  --p "leche 1l:0.89" --p "pan:0.65"
grocerclaw flyer list
grocerclaw flyer show <id>
```

## Agent flow

1. **When the user sends a flyer photo/PDF**:
   - Save the file in the remote workspace (the file is NOT persisted in the
     DB; `source_ref` stays NULL) and run `flyer add <file>`.
   - **Photo**: if the endpoint model declares `supports_vision` in `/models`,
     the image is sent to the LLM (`vision` route); otherwise tesseract OCR
     `spa+eng` runs and the text goes to the LLM (`ocr_tesseract` route). The
     output JSON `extraction.route` says which route was used.
   - **PDF**: text is extracted with `pdftotext -layout` per page (max 5
     pages; `pdf_text` route). If `pdftotext` is missing, the error says how
     to install it (`poppler-utils`).
   - Options: `--store "Mercadona"` (otherwise detected from text/LLM;
     otherwise `desconocida`), `--valid-until YYYY-MM-DD` (otherwise the LLM
     or +7 days), `--title`.
   - **No LLM / manual correction**: `flyer add --manual --store X --p
     "product:price" ...` (always-available mode; repeatable `--p`).
   - Output: `{flyer: {id, store, source_type, title, valid_from,
     valid_until, status, availability_note, ...}, products: [{id, product,
     unit, promo_price, regular_price, quantity_limit, notes,
     verified_in_store, used_at, availability_note}], rejected: [...],
     rejected_count, extraction: {route, source, model, tokens_in,
     tokens_out, cost_usd, action_log_id, ...}}`.
     Entries without a parseable price are discarded and counted in
     `rejected`.
   - Tell the user about the extracted products/promos, **always quoting the
     availability not verified note**, and the `route` when relevant.
2. **When planning** (`suggest plan`):
   - The plan includes `flyer_deal: {flyer_title, store, promo_price,
     regular_price?, unit?, note: "promo de folleto — disponibilidad no
     verificada en tienda"}` and `price_source: "flyer"` when an active promo
     (not used, not expired) is cheaper than the best current price (or there
     is no current price). Show the promo **with the note** and remind that it
     may not be available.
   - `digest morning` adds `flyer_promos` (top 3 active promos by price) with
     the note; report them without inventing products or availability.
3. **When the user says they saw/used it at the store**:
   - Confirm first: "Shall I mark <product> as verified in store?" and only
     after confirmation run:
     ```bash
     grocerclaw flyer use <id> --product "<product>"
     ```
   - Marks `verified_in_store=1` + `used_at` (idempotent; if already used,
     `used_at` does not change). **FORBIDDEN** to use `--add-to-cart` without
     explicit user confirmation; if they confirm, `flyer use <id> --product X
     --add-to-cart` adds it to the cart at the promo price (1 unit by
     default; optional `--qty N`). Quote the availability not verified note
     when citing the promo price.
   - `flyer list` shows status `active`/`expired`/`used` (recalculated:
     expired if `valid_until < today`; used if all its products were used)
     and `active_promos`; `flyer show <id>` shows all products.
4. **To remove a flyer**: `flyer remove <id>` really deletes flyer + products
   and stores a snapshot in `action_log` (`flyer_remove`); it is reversible
   with `flyer remove <id> --undo` (or `flyer restore <id>`). Confirm before
   deleting if the user did not explicitly ask for it.

## Invariants

- **NEVER** assume availability: any flyer price (in `flyer list/show/use`,
  `suggest plan`, `digest`, or your reply) carries the note
  `promo de folleto — disponibilidad no verificada en tienda`.
- Do not invent products or prices: use exactly `products` / `flyer_deal`
  from the JSON; if `rejected_count>0`, say so.
- `flyer use --add-to-cart` and `flyer remove` are writes: confirm with the
  user first (confirm-before-write).
