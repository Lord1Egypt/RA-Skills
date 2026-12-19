# Transactions and account data

## Edit a cart or checkout

1. Read the resource with `get_cart` or `get_checkout`. Copy only the returned `cart` or `checkout` object, not the response envelope.
2. Find the intended line by its top-level `id`, not `item.id` or `parent_id`.
3. Exclude the response-only root `next`; remove fetched `signals` and `attribution`.
4. Change only the requested fields. Do not recalculate totals. Preserve unrelated fields and unknown extensions, including empty objects and arrays such as `payment.instruments`.
5. Call `update_cart` or `update_checkout` with `shop`, `id`, and the edited `cart` or `checkout`.
6. Verify returned items, quantities, prices, messages, and status.

**Bundles (`parent_id`):** Lines carrying `parent_id` are Business-composed, read-only bundle components (expanded from a bundle product or merged from separate items). Component `quantity` is the total across all parent units, and component `totals` are non-additive breakdowns only — show components grouped under their parent, never hide them or add their totals to the parent or root `totals`. Edit or remove a bundle via its top-level parent `id` and `quantity`; on updates, omit `parent_id` lines or echo them unchanged (merchants ignore them and recompose bundles, and may reassign component `id`s). On an invalid nesting graph (unresolved `parent_id`, self-reference, or nesting deeper than one level), do not treat the line as additive or autonomously complete — reject or escalate via `continue_url`.

Mutations accept `meta:{"idempotency-key":key}`. Reuse the same key only for the same intended operation.

## Complete a checkout

1. When you intend to complete the purchase on the buyer's behalf, send `checkout.context.intent` on create and preserve it on every update (an update without it clears it): 100–500 characters in the buyer's language naming the store by name (never a bare hostname such as `example-store.com`), items with quantities, observed total with currency code, and why they want them. Ground the reason in their request and details in observed terms; never invent a reason or missing terms, and keep web addresses, emails, street addresses, and any run of 13 or more digits out (structured terms stay authoritative). On every create, update and complete, send `checkout.context.reviewer`: `human` if the buyer will review and approve the final total with you, `agent` to complete under their spend permission without asking. If the buyer named a saved card or needs a saved delivery address, call `get_account` for `addresses[]` and the chosen card's `id` (its Wallet UUID) from `selectable_instruments[]` only.
2. Treat checkout status as authoritative. Resolve `incomplete` messages. For `requires_escalation`, give the user its `continue_url`. Proceed only from `ready_for_complete`; do not recreate Checkout's eligibility decision from `get_account` spend permissions.
3. Inspect the latest checkout (call `get_checkout` first if it may be stale). When checkout returns `checkout_summary` for buyer review, send it word for word as a paragraph of its own — keep its sentences in order, never split it into a list or add to it (put any extra context before or after) — and wait for the buyer's yes to those terms; an earlier request to buy is not approval, and `ready_for_complete` only means the API can accept the call. If `checkout_summary` names a card the buyer did not choose, select the chosen card's offered checkout instrument (`selected: true` on it alone) via `update_checkout` and present the new summary; if that card is not offered, ask the buyer to pick an offered card. Without a summary, use `continue_url` if your integration requires one, otherwise confirm merchant, items, quantities, total and instrument unless checkout established spend-permission coverage.
4. Send `complete_checkout` once, and never again, even with the same key. Copy the confirmed entry from the latest checkout's `payment.instruments[]` whole (matched by `id`, never the `get_account` entry whose fields differ, and never built from id/handler/display or with an invented credential or `approval_id`), add top-level `selected: true`, and send it as the single entry in `payment.instruments`. Exception: for a listed `dev.shopify.card` handler, you may build its card instrument from the buyer's Shopify vault credential. Send updated `checkout.context.intent` with `complete_checkout` if missing or if final terms changed since create (omit if unchanged), plus `checkout.context.reviewer`. Intent does not authorize payment; the merchant remains authoritative for freshness, readiness, and offered instruments. No separate spend request is needed for checkout, including after failure, decline, escalation, or browser review. Only `completed` with an `order.id` confirms purchase; for any other status or error, report every message and disclosure, follow `next[]` and [Recover a write](#recover-a-write), and share `continue_url` when returned.

## Complete a purchase with a spend permission

A spend permission is the user's approval, given ahead, for this agent to pay for purchases up to a limit. Checkout checks whether the spend permission covers each purchase. If the permission does not cover the purchase, the buyer must approve it. Use the checkout status and `next[]` guidance to see how the buyer can approve it. Use this section when `get_account` lists an `active` spend permission, or when checkout asks for `context.intent`. A spend permission with `shops` is only for those stores; one without `shops` is for every store. At a store named in `shops`, only that store's spend permission applies, not the one for every store.

1. Send `checkout.context.intent` on create and keep it on every update using the summary rule above.
2. If checkout returns `incomplete` with a message at `$.context.intent`, add it with `update_checkout`, or give the user `continue_url`.
3. At `ready_for_complete`, check that the merchant, items, quantities and total are what the user asked for. If you sent `context.reviewer:agent`, checkout established that the permission covers this purchase: complete without a second confirmation. Otherwise: if checkout returns a summary for buyer review, have the buyer approve it as described above. Without a summary, skip a second confirmation only if checkout established that the permission covers this purchase and the buyer’s terms still match. An active permission in `get_account` plus `ready_for_complete` is not evidence of coverage. If coverage or instrument choice is unclear, ask the buyer.
4. `requires_escalation` means the permission does not cover this purchase: give the user `continue_url`. Do not retry, split the purchase or switch cards to get around it.

You do not need to call `get_account` before a checkout; without an active spend permission, every purchase keeps the confirmation above.

## Pay through a website's card form

Choose the purchase path before requesting approval. Shop search results provide `seller.domain`; use Shop's structured checkout directly.

For a purchase URL, inspect its HTTP headers and HTML. A `powered-by` header naming Shopify, or `rel="buy"` with `dev.shopify.shop_pay` among its payment handlers, identifies a Shop checkout path: use Shop tools with that store. If neither appears on the page, inspect the checkout page before requesting approval.

Use a spend request only when the chosen path requires entering a card into the website's checkout form. A failed Shop checkout or `requires_escalation` is not permission to switch paths. The buyer reviews the payee, purchase terms, saved card and spending limit before approving the spend request. Follow these steps in order:

1. Read the site's checkout terms. Use its stated currency and total; never convert prices or invent missing details. Include the business country only when the site states it. Call `get_account`: take the card the buyer chose from `selectable_instruments`, and the delivery address from `addresses[]`.
2. Before the create, choose one unique opaque key for this merchant checkout (1–255 visible ASCII characters, no spaces or `?`; a fresh random string, UUID, or unique checkout/attempt ID, never personal or payment data) and keep it. Send it as `meta.idempotency-key` on each `create_spend_request` for this checkout, including retries after a refusal: a repeat with the same terms, intent and key gets the same spend request, or a refusal that says why, never a second one. A new checkout gets a new key.
3. Create the spend request with that key. Write `context.intent` from the buyer's request in 100 to 500 characters in the buyer's language: the item, the business and the total with its currency. Never invent a reason. Name the business, but write no web address (not even a bare domain such as `example.com`), email, street address or run of 13 or more digits, such as a card or order number. Send the same intent on each create for this checkout. Set `approval_limit` to the most the buyer agreed to pay, and send `instrument_id` only for the card the buyer chose. On `invalid_buyer_prompt`, correct the intent as its `reason` says and create again with the same key. On `buyer_prompt_mismatch`, do not repeat the call.
4. Read `next[]`. A `pending` request has a `continue_url`: share it with the buyer to complete the remaining steps. Do not guess which step is pending. An `approved` request needs no link. On `checkout_already_consumed`, the approval was already used. Check the merchant's records before reporting the outcome. Do not pay again or create another spend request.
5. Once the request is approved, call `get_spend_request` with `include:"card"` to request the card. If a `card` is returned, enter it only into the approved merchant's checkout form, exactly as returned. Never copy or write it yourself into a file, a shell command, chat, logs or other output.
6. Report the site's result once with `complete_spend_request`. Report `success` only when the site confirms the order, with `order.total` in minor units and `order.currency`, and `order.id` and `order.permalink_url` when the site shows them. Otherwise report `error`, always with a `failure_code` and a `message` that says what happened: use `abandoned` when you or the buyer stopped (including changed total, items or terms), or the closest of `captcha`, `anti_bot_script`, `cdn_block`, `waf_block`, `dns_block`, `rate_limited`, `login_required`, `3ds_challenge`, `page_inaccessible`, `timeout`, `site_error`, `payment_declined` and `other` when the site stopped payment. If you cannot tell whether the site charged the card, say so in `message`.

Updates are partial: send only changed fields to `update_spend_request`. Omitted fields stay unchanged, lists replace their previous values, and supplied address fields merge with the saved address.

`cancel_spend_request` cancels only the request; it does not cancel or refund the merchant's purchase or revoke an issued card. The request's `expires_at` is its approval/retrieval deadline, not card expiry. `consumed` alone does not prove card issuance, delivery or merchant payment.

Use `display.funding_instrument` to name the saved card funding the purchase; the issued card's `display.last_digits` identifies the payment to the merchant. Present returned description labels as is, otherwise brand and last digits.

If an error is returned, follow its retry guidance. If the operation cannot complete, report the error. An error recording the purchase result does not mean the purchase failed.

## Recover a write

Trust returned state when it resolves the outcome. Spend-request failures follow the rule above instead. For a timeout or ambiguous cart or checkout write, read the resource first. Except for checkout completion, repeat only the exact original request with the same idempotency key; never start a new purchase or spend request to recover an uncertain one. If a create returned no ID and had no key, report the outcome unknown and stop. Preserve successful results from other merchants.

`complete_checkout` is excluded from repetition, even with the same key. After an uncertain completion, read `get_checkout`; only `completed` with an `order` confirms the purchase. Report any other state, or a failed read, as not confirmed; give the user a returned `continue_url` and stop. Never complete again or buy a replacement to recover it.

## Use the user's Shop account

`get_account` reads the connected Shop identity and wallet: saved addresses, approved and pending spend permissions, and saved payment methods with the account's preferred card. `search_orders` and `get_order` read the orders and packages Shop tracks for the account. Use these operations to understand the user and complete their task; a successful `get_account` also confirms that Shop is connected.

On `auth_required`, follow the binding's sign-in path, then retry. An operation-local `insufficient_scope` means the agent lacks the access named in `required_scope`: that call was not executed, and other Shop tools are unaffected. Explain the limit; do not retry automatically or switch tools to work around it. A missing field means no result was returned; use messages to distinguish a skipped read from an unavailable one. An empty list means the field was checked and nothing was available. Use only returned information. Do not copy `buyer.email` into checkout. Copy a selected `addresses[]` entry unchanged when checkout needs a saved delivery address.

## Create, read, change or cancel a spend permission

Use `create_spend_permission` when the user asks this agent to pay for purchases without approving each one, or accepts your offer after a finished checkout. Never offer or suggest one while the user is choosing items or checking out: it is never a step toward the current purchase, and its absence never blocks or delays one. Once the purchase is placed or the user says they paid, you may offer once to set one up for next time, only when both `create_spend_permission` and `complete_checkout` are among your tools and you know of no active spend permission for that store. If the user declines or does not answer, do not raise it again. Send one `spend_permission` object with the limit the user stated; the tool's schema describes each field. Set `period`, `shops` or `instrument_ids` only when the user asked for a period, a store or a card. Write `context.intent` from the user's own words. You can fix formatting without asking again, but never guess what the user means or change their terms.

`get_account` lists pending requests with `expires_at` and `continue_url` (when available). Share the existing link if the user repeats a pending request (they can adjust the limit there before approving), or create a new request if they want different terms. If `create_spend_permission` fails with an uncertain outcome, check `get_account` instead of retrying automatically; share a matching pending link if one appears, otherwise tell the user a request may be pending. If a currency is refused, ask the user for a supported currency; never convert amounts automatically.

After the user acts on a review link, call `get_spend_permission` (using the ID from create or `get_account`) and use only the returned status and terms; treat an unknown status as not approved. If a listed entry returns `not_found`, it may be a legacy budget — direct the user to `get_account`'s `manage_connection` link rather than picking another permission. Use `update_spend_permission` for term changes (sending only changed fields; the store cannot change) and `cancel_spend_permission` only when the user explicitly asks to stop a permission; nothing takes effect until confirmed via `continue_url`. When changing `approval_limit`, a periodic limit (`P1W`/`P1M`) still counts spend already used in the current period, while a non-periodic limit starts fresh from zero — tell the user which applies.

## Search orders

Use `search_orders` for personal orders. Sign-in is required. Do not ask for a merchant order ID first. Use query text for merchant, item, or order number. Shop tracks every order from any store. By default only in-progress orders are returned; set `filters.status: all` to search the full order history, including when the default returns nothing. Refine the query and the date filters before reporting an order as not found. `shipments` are packages Shop is tracking without their order, usually found in email.

| Optional field | Values |
|---|---|
| `filters.status` | `in_progress` (default), `all` searches the full order history. |
| `filters.date` | `{from?,to?}`, inclusive placement dates, `YYYY-MM-DD`. |
| `pagination` | `{limit?,cursor?}`; copy returned cursors unchanged. |

Order prices and totals are integer minor units in the order's `currency`. `XXX` means no known currency; Shop order history uses hundredths, so `1250` represents `12.50` without a currency symbol. Distinguish line totals from a missing order total; never combine amounts with unknown or different currencies into one spending total.

Read returned events, expectations, tracking, `permalink_url` and each record's `messages` when present. Missing data is unknown, not zero, unpaid or undelivered: a record can omit `line_items`, and a line can omit its price, totals or quantity. Each `fulfillment.events[]` entry is one shipment's latest known snapshot. “Fulfilled” or “label created” does not prove shipment or delivery.

## Read one order

Use `get_order` to reread an order or package from `search_orders`. Copy its `id` from `orders[]` or `shipments[]` unchanged. Sign-in is required; call it directly without checking the account first.
