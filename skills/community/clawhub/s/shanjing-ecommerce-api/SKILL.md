---
name: shanjing-ecommerce-api
description: >-
  Caller-side integration guide for the Shanjing Ecommerce API Gateway
  (official Taobao & Tmall procurement ordering, https://ecommerce-api.shanjing-inc.com).
  Use when integrating or debugging product search, item details, image search,
  mpId/mpSkuId matching (product/get), order dry-run calculation (order/render),
  purchase order creation (order/create), order query (orders/query), async
  order cancellation (asyn/cancel), or token refresh. Incorporates
  production-verified field names, JSON-string address encoding rules, and
  contract pitfalls aligned with /docs and /openapi.json.
---

# Shanjing Ecommerce API Integration Skill (Caller Guide)

- **Base URL**: `https://ecommerce-api.shanjing-inc.com` (**production only — no sandbox environment**)
- **Authentication & Route Prefix**: `Authorization: Bearer <access_token>` on all `/rest/taobao/*` endpoints (authenticated with an admin-approved seller access token).
- **Pricing & Environments**: Start free with an auto-provisioned real-environment Test Application (time-limited virtual test token `test_...`, 2 whitelisted products, 6 core routes; test orders stop at `order/create` with no settlement). Production plans are Pro ($29/mo, 1 account) and Scale ($45/mo, up to 10 accounts) with 0% gateway order commission (`https://ecommerce-api.shanjing-inc.com/pricing`).
- **Obtaining Production Credentials**: Upgrade in `/console`, complete seller OAuth authorization at `https://ecommerce-api.shanjing-inc.com/oauth/taobao-global`, then request Seller ID activation via `https://ecommerce-api.shanjing-inc.com/docs/guides/become-a-developer` (WeChat `dreamdesky` / email `dream#shanjing-inc.com`) to enable your `access_token` / `refresh_token`.

---

## 1. Standard End-to-End Call Flow

Follow this sequence strictly — do not skip prerequisite steps:

1. **Product Discovery & Details (Read-only)**
   - Keyword search: `GET /rest/taobao/traffic/item/search` (use Chinese `keyword` values for best results)
   - Image search: `POST /rest/taobao/upload/image` (get `image_id`) → `GET /rest/taobao/traffic/item/imgsearch`
   - Item details & SKUs: `GET /rest/taobao/traffic/item/get` (required: `item_resource=taobao`, `item_id`)
2. **Product Matching for Order IDs (Read-only, mandatory before ordering)**
   - `GET /rest/taobao/product/get?item_id=<TAOBAO_ITEM_ID>`
   - Extract product-level **`mp_id`** and SKU-level **`sku_list[].mp_skuId`**, along with `status`, `begin_amount`, and `postFee`.
   - Do **not** pass raw Taobao `item_id`/`sku_id` from `traffic/item/*` into ordering endpoints; ordering requires `mp_id` and `mp_skuId`.
3. **Order Render / Dry-Run Calculation (Read-only, zero side effects)**
   - `POST /rest/taobao/purchase/order/render`
   - Verify `result.data.unavailable_sku_list` is empty and read the exact payable total (`total_real_pay_price.amount`, in CNY fen) and `mainland_shipping_fee`.
4. **Create Purchase Order (HIGH-RISK WRITE — creates real order)**
   - `POST /rest/taobao/purchase/order/create`
   - Supply a unique idempotency key (`outer_purchase_id`), `purchase_amount` (in fen, from `render`), `order_line_list` (JSON string), and `receiver` / `warehouse_address_info` (**both must be JSON strings**).
   - Returns `purchase_id`, `sub_purchase_order_id`, `estimate_amount`, and `payment_url`.
5. **Order Query & Cancellation**
   - Query (read-only): `GET /rest/taobao/purchase/orders/query?outer_purchase_id=<OUTER_PURCHASE_ID>`
   - Async cancel (write): `POST /rest/taobao/purchase/order/asyn/cancel` (`purchase_id`, `cancel_reason`, optional `sub_purchase_orderId_list`); poll `orders/query` to confirm `TRADE_CLOSED`.
6. **Token Refresh**
   - Preferred unauthenticated endpoint: `POST /auth/token/refresh` with JSON body `{"refresh_token": "<REFRESH_TOKEN>"}`.

---

## 2. Six Production-Verified Rules (Synced with Self-Hosted `/docs` & `/openapi.json`)

All rules below were verified directly against production and are fully synced into our self-hosted OpenAPI 3.0.1 docs (`/docs` and `/openapi.json`). Always follow these verified runtime rules:

1. **Address fields in POST bodies MUST be JSON strings, NOT nested JSON objects**
   - `warehouse_address` and `receiver_address` in `order/render`, as well as `receiver` and `warehouse_address_info` in `order/create`, must be serialized with `JSON.stringify(...)` and passed as string values. Sending nested JSON objects triggers `InvalidParameter: null#warehouse_address`.
2. **`order/render` accepts ONLY the snake_case example keys**
   - Top-level keys must be: `need_supplychain_service`, `render_item_List` (**capital `L`**), `warehouse_address`, and `receiver_address`.
   - Inside the serialized address JSON string, the mobile phone key must be **`mobile_phone`** (`mobilePhone` fails with `VERIFY_GLOBAL_ADDRESS_FAIL`).
   - CamelCase top-level keys from legacy upstream schemas fail with `MissingParameter`.
3. **`order/create` rules: omit `need_supply_chain_service` & note pricing/payment semantics**
   - **Never send `need_supply_chain_service`** (unsupported by upstream).
   - `estimate_amount` in the create response may reflect the promotional price, whereas the actual payable amount recorded on the order (`orders/query` → `purchase_amount`) matches `render`'s `total_real_pay_price.amount`.
   - `payment_url` returns the seller distributor console order list (`https://distributor.taobao.global/apps/order/list`), not a guest checkout link — it redirects (`302`) to seller login.
4. **Responses use mixed snake_case and camelCase, with mixed price units**
   - Parse actual runtime keys: `item_id`, `sku_list`, `mp_id` (integer), `mp_skuId` (mixed case), `postFee` (inside `sku_list[]`), `purchase_id`, `sub_purchase_order_id`, `payment_url`, and `purchase_orders`.
   - Price units: `traffic/item/search` returns **CNY yuan** (strings); all other endpoints (`item/get`, `product/get`, `render`, `create`, `orders/query`) return **CNY fen** (integers, 100 fen = 1 CNY).
5. **Set a standard `User-Agent` and retry transient upstream timeouts**
   - Default script User-Agents such as Python `urllib` are blocked by Cloudflare with `HTTP 403 Error 1010 (browser_signature_banned)`. Always set a standard `User-Agent` header.
   - Upstream occasionally returns `ISP / ServiceTimeout` on `order/render`; implement bounded exponential backoff retries for read-only calls and idempotent `order/create` calls (reusing the same `outer_purchase_id`).
6. **One active token pair per `seller_id`**
   - Re-authorizing via OAuth or calling `/auth/token/refresh` immediately overwrites the stored `access_token` at the gateway, causing any older `access_token` to fail with `HTTP 401 IllegalAccessToken`. Centralize token storage and refresh in a single coordinator service.

---

## 3. Real-Environment Test Application Rules (Not a Sandbox)

New developer accounts automatically receive 1 **Real-Environment Test Application** (time-limited virtual Bearer token prefix `test_...`) at `https://ecommerce-api.shanjing-inc.com/console`:

- **Real Environment, Stops at Order Creation**: Test applications call live Taobao & Tmall endpoints across **6 core integration routes** (`item/search`, `item/get`, `product/get`, `order/render`, `order/create`, `orders/query`) under whitelist and test risk-control rules. Test orders stop at `order/create` — **no payment settlement, cancel (`asyn/cancel`), or token refresh routes are provided in test mode**. Always validate with read-only `product/get` and `order/render` first.
- **2-Product Add-Only Whitelist (Fail-Closed)**: Before calling product/order endpoints, the user must add 1–2 **official full Taobao/Tmall product URLs** (`item.taobao.com` / `detail.tmall.com`; short links like `tb.cn` are rejected) in `https://ecommerce-api.shanjing-inc.com/console`. Added products are **locked (add-only, cannot be modified or deleted by the user)**; non-distributable products fail validation and do not consume a slot.
- **Agent Error Recovery**:
  - `403 TestWhitelistEmpty` or `403 ProductOutOfScope` → Tell the user to open `https://ecommerce-api.shanjing-inc.com/console` and add the official full Taobao/Tmall product URL (max 2 items). If 2/2 slots are full, direct them to contact WeChat `dreamdesky` or email `dream#shanjing-inc.com`.
  - `403 OrderLimitExceeded` or `403 QueryOutOfScope` → Ensure `outer_purchase_id` matches any configured test prefix rule.
  - `401 TestAuthorizationExpired` → The time-limited virtual test token expired; direct the user to contact support to extend testing or unlock Production Applications.

---

## 4. Security & Production Safety Guardrails

- **Never hardcode or log credentials**: Inject `access_token` and `refresh_token` exclusively via environment variables (e.g., `ECOMMERCE_API_TOKEN`) or a secrets manager. Redact `Authorization` headers in all logs.
- **Guard all production writes**: Because there is no sandbox, never invoke `purchase/order/create` or `purchase/order/asyn/cancel` without explicit authorization, item/quantity/amount limits, and a prior passing `product/get` + `order/render` check.

---

## 5. References & Helper Client

| Need | File |
| :--- | :--- |
| Full endpoint catalog (all 10 endpoints), verified request/response fields, and copy-paste curl/JSON templates | [references/endpoints.md](./references/endpoints.md) |
| Doc-vs-production discrepancy table, error code troubleshooting matrix, token lifecycle, and retry best practices | [references/pitfalls-and-errors.md](./references/pitfalls-and-errors.md) |
| Zero-dependency Python 3 client (read-only CLI + full SDK with safe `User-Agent` and JSON-string address encoding) | [scripts/client.py](./scripts/client.py) |
| ERP idempotent ordering workflow (dry-run, budget check, `outer_purchase_id` dedupe, timeout reconciliation) | [examples/erp_idempotent_order.py](./examples/erp_idempotent_order.py) |
| AI Agent human-approval gate & anti-price-drift re-verification wrapper | [examples/agent_approval_gate.py](./examples/agent_approval_gate.py) |
