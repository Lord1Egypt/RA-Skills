---
name: receipts
description: Process receipt photos with OCR, LLM extraction, confirmation and itemized apply.
version: 1.0.0
metadata:
  openclaw:
    emoji: "🧾"
    homepage: https://github.com/jasonjimnz/grocerclaw-openclaw
    requires:
      bins:
        - grocerclaw
---

Requires the GrocerClaw CLI on PATH (`grocerclaw`) — install from https://github.com/jasonjimnz/grocerclaw-openclaw (quickstart.sh).

**Language:** Respond in the user's language (Spanish or English), matching the incoming message. Never mix languages in one reply. Do not translate product names, brand names, store names or user-provided strings.

# Receipts (GrocerClaw)

Use this skill when the user sends or points to a purchase receipt photo. The
flow is: OCR → extract items **with a category per item** → **confirm** →
apply.

## Flow

1. **OCR**: run with `exec`:

```bash
grocerclaw receipt ocr "<image_path>"
```

   Returns JSON with `receipt.id`, `receipt.ocr_text` and `receipt.applied=false`.

2. **Extraction (structured output)**: run with `exec`:

```bash
grocerclaw receipt extract <receipt_id>
```

   Calls the configured OpenAI-compatible LLM (local vLLM / llama.cpp / Ollama
   or optional API endpoint) with `response_format: json_schema` (JSON
   guaranteed by the provider) and returns:

**Extraction path (vision-first):** before extracting, the command probes
the LLM (`GET /models`, `supports_vision` flag — same as flyers). If the
model has vision it reads the receipt **directly from the photo**
(`extraction_path: "vision_llm"`), skipping OCR; if it has no vision it uses
the OCR text (`extraction_path: "ocr_llm"`). If the vision path fails it
falls back to OCR automatically. Check `extraction_path` in the response and
mention it when reporting.

```json
{"source": "llm_json_schema", "schema_valid": true, "model": "nvidia/Qwen3.8-27B-NVFP4",
 "extraction": {"store": "Alcampo", "date": "2026-12-17", "currency": "EUR", "total": 12.5,
   "items": [{"product": "tomate", "qty": 2.0, "unit": "kg", "price": 1.5, "category": "alimentacion"}, ...]},
 "errors": [], "fallback_reason": null}
```

   - Use `extraction.items` (each with `product, qty, unit, price, category`)
     and `extraction.store` / `extraction.total` as the base proposal.
   - `price` is the **unit** price; `total` is the total amount paid on the
     receipt.
   - **Fallback**: if `source` is `fallback_heuristic` (the API failed, did
     not answer with `response_format`, or the JSON failed schema
     validation), review `ocr_text` with `receipt show <receipt_id>` and fix
     or complete the items manually; tell the user the extraction was
     heuristic. `schema_valid` must be `true` in both cases.
   - If the user asks for "no LLM" or the endpoint is unavailable, you can run
     `receipt extract <receipt_id> --no-llm` (forces fallback).
   - Always check that items and total make sense against the OCR; if a
     quantity/price is missing, ask before continuing.

3. **Confirmation (mandatory)**: show the user the proposed list (products,
   quantities, unit price, category and computed total) and ask for explicit
   confirmation. Do not apply anything without a "yes"/"apply".

4. **Apply** (itemized, recommended): run with `exec`:

```bash
grocerclaw receipt apply <receipt_id> \
  --items '[{"product":"tomate","qty":2,"unit":"kg","price":1.50}, ...]' \
  --categories '["alimentacion","alimentacion","higiene"]' \
  --store "Alcampo"
```

   - `--items`: `extraction.items` as-is (the CLI ignores `category` inside
     `--items`; pass it in `--categories`) or the corrected list after
     confirmation.
   - `--categories`: JSON list **aligned with the items** (same order and
     count), taken from `extraction.items[i].category`. With `--categories`,
     **one expense per item** is created (`description` = product, `category`
     = the item's category, `source: receipt`) and the store×product
     reference **prices** are updated with the unit price.
   - If the LLM did not return a category for an item, pass `null` (or `""`)
     at that position: the CLI auto-fills it with `categorize` (groceries
     rules / learned memory / `alimentacion` default) and reports it in
     `category_sources` and in `parsed_json[i].category_source`. If the LLM
     did return it, it is respected (`provided`) and learned for future
     expenses. The response includes `category_sources: [{product, category,
     source}]`.
   - `--store`: `extraction.store` if not null.
   - `--total`: computes `sum = Σ qty × price`; if `sum` differs from
     `extraction.total` (promotions/discounts), pass `--total
     <extraction.total>`. The paid amount is split proportionally across
     items and the difference is reported in `reconciliation`. If it matches
     (or the total is 0/unknown), you can omit `--total`.
   - **Without `--categories`** → legacy mode: a single expense with
     `--category` (default `alimentacion`) and the total; use it only if the
     user asks for it.
   - Response: `itemized: true`, `expenses` (list), `expense_total`,
     `prices_updated`, `inventory`, `reconciliation`, `warnings`.
   - A receipt can only be applied once (if already applied, error).

   **Promotions/discounts (`--total`)**: if the receipt has discounts that
   are not product lines (coupons, offers, "total without promotions"), add
   `--total <actual amount paid>`. In itemized mode the paid amount is split
   proportionally across items (sum of expenses = paid total) and the
   discrepancy with the lines is reported in `reconciliation`
   (`lines_total`, `paid_total`, `difference_pct`, `warning`, `method`).
   Example DIA receipt with a −1.00 € offer: lines 41.63 € → `--total 40.63`.

   **>2 % warning**: if the sum of items differs by more than 2 % from the
   receipt total (read from the OCR as `TOTAL …`) or from the paid total, the
   response includes `reconciliation.warning: true` and `warnings` with the
   message. It does not block the apply: flag it to the user and apply what
   they confirm. If it is a known discount, explain it with `--total`.

## Queries

```bash
grocerclaw receipt list
grocerclaw receipt show <receipt_id>
grocerclaw expense list   # shows description per item
```

Example: "here is the Alcampo receipt" (photo) → OCR → item proposal with
categories and total → "shall I apply it?" → "yes" → `receipt apply --categories …`.


## Undo an applied receipt (`receipt undo`)

If the user says they made a mistake with a receipt or asks to undo it:

1. Locate the receipt with `receipt show <receipt_id>` / `receipt list` (id
   and `applied`).
2. **Confirm** with the user before undoing (reverts inventory and expenses;
   audited in `action_log`).
3. Run with `exec`:

```bash
grocerclaw receipt undo <receipt_id>
```

Returns JSON: `undone: true`, `expenses_marked_undone`, `expense_total_reverted`,
`audit_expense_id`, `inventory_reverted` (restored products and quantities),
`receipt` (with `applied: false`), `action_log_id`, `apply_log_id`.

- **Expenses are not deleted**: the receipt's expenses move to
  `status='undone'` and an audited cancellation expense is inserted
  (`description: "ANULACIÓN recibo #N"`, negative amount,
  `status='undone'`). The month balance returns to what it was before applying.
- Inventory is reverted exactly to how it was before applying the receipt;
  the receipt is left `applied=false` and can be applied again corrected with
  `receipt apply` (reference prices are not reverted).
- If the receipt is not applied, the CLI returns an error ("not applied"):
  explain it without retrying.

## Package units and sizes (`unit` and `size`)

In `--items`/LLM extraction each item accepts an optional `size` (package
size in its unit; default 1): "ACEITE 500 ML 1,90" → `{"product": "aceite",
"qty": 1, "unit": "ml", "price": 1.90, "size": 500}`. On apply, the store
price is updated with unit/size and `unit_price = price/(size×factor)`
(3,80 €/l); "1 L 3,20" → 3,20 €/l.

## Waiting for LLM extraction results

`receipt extract` calls the local vLLM and can take **>10 s** (up to ~25 s
with 18-item receipts). The `exec` tool returns a handle after 10 s by
default (`yieldMs=10000`); if you answer "in progress, I'll tell you when it
finishes", the user is left without the figures.

- Run `receipt extract` with `exec` using **`awaitResults: true`** (waits up
  to 2 minutes and returns the full JSON in the same call).
- If it already went to the background (`Command still running`), **do not
  answer yet**: wait for the completion notification or use `process poll`
  until you have the JSON, and then report the total and item count with the
  real figures.
- Do not invent total/items while the extraction is running.


## One-step photo batch (`receipt batch`)

When the user sends a **receipt photo** (`.jpg`/`.png`) and wants it applied
in one go (single confirmation), use the batch; the classic `receipt ocr` →
`receipt extract` → `receipt apply` flow stays intact for itemized/manual
cases.

```bash
grocerclaw receipt batch "<photo_path.jpg|png>" [--store "Mercadona"]
grocerclaw receipt batch "<photo_path.jpg|png>" --apply
grocerclaw receipt undo <batch_id>
```

- **Step 1 — PREVIEW (without `--apply`, READ-ONLY)**: extraction is
  **vision-first** — if the LLM supports vision it reads the photo
  directly before OCR; otherwise it runs tesseract OCR + LLM extraction
  (same contract as `receipt extract`). The batch **writes nothing**
  (no receipt, no expenses, no inventory, no action_log). Returns:
  `applied=false`, `dry_run=true`, `requires_confirmation=true`,
  `receipt_id=null`, `batch_id=null`, `items` (product, `qty`/`quantity`,
  `unit`, `price`/`unit_price` — `null` if `unpriced`, `line_total`, proposed
  category, `unpriced`), `items_count`, `store`, `date`, `total`,
  `declared_total`, `reference_total`, `lines_total`, `difference`,
  `difference_pct`, `threshold_pct=2`, `warning` (>2 %), `reconciliation`,
  `warnings`, `unpriced_count`/`unpriced_items`, `extraction_path`
  (`vision_llm` | `ocr_llm`), `extraction`
  (source/model/fallback/tokens/cost) and `ocr_text`.
- **Step 2 — MANDATORY CONFIRMATION (confirm-before-write)**: show the user
  the preview summary (items, quantities, unit price, `total` vs
  `lines_total`, discrepancy and `warning` if >2 %, store/date, and flag any
  `unpriced`). Ask explicitly whether to apply it. **NEVER run `--apply`
  without user confirmation.**
- **Step 3 — APPLY (`--apply`)**: applies the batch as **ONE receipt** (one
  `receipts` row + itemized items + inventory + expenses + store prices when
  a store is known) with **one `action_log` action of kind
  `receipt_apply_batch`**. Returns `applied=true`, `receipt_id`,
  **`batch_id` (= receipt_id)**, `action_log_id`, `expenses_count`,
  `expense_total`, `inventory`, `prices_updated`, `reconciliation`,
  `warnings` and the final items with `expense_amount`.
- **Items with unreadable price**: marked `unpriced: true` with
  `price/unit_price: null`; applied **without a price** (no price is invented
  and no reference price is updated). Tell the user about the `unpriced` ones.
- **Undo**: `receipt undo <batch_id>` works like receipt undo (voids its
  expenses with audit, reverts inventory, marks `receipt_apply_batch` as
  `undone`, leaves the receipt `applied=false`). If the user changes their
  mind, run it and confirm the result.
- `--store X` forces the store (otherwise the one from extraction or detected
  from OCR); the receipt `total` comes from extraction/declared total and if
  it differs from the item sum it is split proportionally on `--apply`.
