# Production Pitfalls, Contract Rules & Troubleshooting

Every item below was verified directly against production (`https://ecommerce-api.shanjing-inc.com`) and is now fully synced with our self-hosted `/docs` site and `/openapi.json` (resolving historical upstream doc discrepancies).

---

## 1. Legacy Upstream Docs vs. Verified Production Behavior

| Endpoint | Legacy Upstream Docs | Actual Production Runtime | Required Caller Implementation |
| :--- | :--- | :--- | :--- |
| `order/render` & `order/create` | `warehouse_address`, `receiver_address`, `receiver`, `warehouse_address_info` shown as JSON objects | Sending objects fails with `InvalidParameter: null#warehouse_address` | **Always serialize address objects with `JSON.stringify` into JSON strings** |
| `order/render` | OpenAPI Schema uses camelCase (`needSupplychainService`, `renderItemList`, `mobilePhone`) | CamelCase fails with `MissingParameter: receiver_address` / `VERIFY_GLOBAL_ADDRESS_FAIL` | Use snake_case top-level keys (with capital `L` in **`render_item_List`**) and **`mobile_phone`** inside address JSON |
| `order/create` | Schema lists `need_supply_chain_service` (noted as unavailable) | Omitting the field succeeds on the first attempt | **Never pass `need_supply_chain_service`** |
| `traffic/item/search` | Response schema uses `tbItemId`, `couponPrice`, `shopName` | Returns snake_case `item_id`, `coupon_price`, `shop_name`; `price` is a string in **CNY yuan** | Parse snake_case keys and handle yuan-to-fen unit conversion carefully |
| `product/get` | Response schema lists `mpId` (string), `skuList[].mpSkuId`, top-level `postFee` | Returns `mp_id` (integer), `sku_list[].mp_skuId` (mixed case), and `postFee` inside `sku_list[]` | Handle integer `mp_id` and read `mp_skuId` / `postFee` from the selected SKU entry |
| `order/create` vs. `orders/query` | No note on price field difference | `create` returns promotional `estimate_amount`; `orders/query` records coupon-adjusted `purchase_amount` (matching `render.total_real_pay_price`) | Use `render.total_real_pay_price` and `orders/query.purchase_amount` as authoritative payable amount |
| `order/create` (`payment_url`) | Described simply as "payment URL" | Returns `https://distributor.taobao.global/apps/order/list`, which responds `302` to seller login | Treat as a seller-console order list link, not an unauthenticated checkout URL |
| `orders/query` & `asyn/cancel` | Unusual spelling/casing (`BULIDING`, `sub_purchase_orderId_list`) | Upstream enforces exact spelling/casing | Pass `BULIDING` and `sub_purchase_orderId_list` verbatim — do not "fix" them |

---

## 2. Error Code & Troubleshooting Matrix

| HTTP | Error Code (`code` / `error_code`) | Layer | Likely Cause | Action |
| :---: | :--- | :--- | :--- | :--- |
| `403` | `1010` (`browser_signature_banned`) | Cloudflare WAF | Blocked default script `User-Agent` (e.g., Python `urllib`) | Set an explicit, standard `User-Agent` header |
| `401` | `MissingAccessToken` | Gateway | Missing or empty `Authorization: Bearer` header | Verify header formatting and token injection |
| `401` | `IllegalAccessToken` | Gateway (`request_id` matches `cf-ray` prefix) | Token not found in gateway DB: transcription typo (e.g., `0` vs `O`, `I` vs `l`), or overwritten by a newer OAuth/refresh for the same `seller_id` | Verify the latest active token from your credential store; prevent concurrent refreshes; do **not** retry blindly |
| `403`/`401` | `ApplicationDisabled` | Gateway | Seller authorization is not approved (`status=1`), or the linked application has been disabled (`status=2`) | Re-enable the application in `/console` or contact a platform administrator to approve/enable the `Seller ID` |
| `403` | `TestWhitelistEmpty` | Gateway (Test App) | Test Application has 0 whitelisted products configured (Fail-Closed) | Add up to 2 official full Taobao/Tmall product URLs at `https://ecommerce-api.shanjing-inc.com/console` (add-only; no `tb.cn` short links) |
| `403` | `ProductOutOfScope` | Gateway (Test App) | Requested `item_id` or `mp_id` is not in the Test Application's 2-product whitelist | Add the official product URL in `https://ecommerce-api.shanjing-inc.com/console` (or contact WeChat `dreamdesky` / email `dream#shanjing-inc.com` if 2/2 slots are full) |
| `403` | `OrderLimitExceeded` | Gateway (Test App) | `outer_purchase_id` does not match the configured test prefix rule | Add the configured test prefix to `outer_purchase_id` or upgrade to a Production Application |
| `401` | `TestAuthorizationExpired` | Gateway (Test App) | The time-limited virtual test token (`test_...`) has expired | Contact support (WeChat `dreamdesky` / email `dream#shanjing-inc.com`) to extend testing or unlock Production Applications |
| `503` | `TestPoolUnavailable` | Gateway (Test App) | Shared test pool upstream credential is not configured or expired | Retry later or notify operations to refresh the shared test pool |
| `200` | `InvalidParameter` (e.g. `null#warehouse_address`) | Taobao upstream | Address field sent as a JSON object instead of a JSON string, or invalid field format | `JSON.stringify` address objects before embedding in POST JSON |
| `200` | `MissingParameter` (e.g. `receiver_address`) | Taobao upstream | CamelCase top-level keys sent instead of snake_case | Switch to `need_supplychain_service`, `render_item_List`, `warehouse_address`, `receiver_address` |
| `200` | `VERIFY_GLOBAL_ADDRESS_FAIL` | Taobao upstream (`result.error_code`) | Missing required address sub-field (commonly `mobilePhone` used instead of `mobile_phone`) | Use `mobile_phone` and populate `country/state/city/district/address/name` |
| `200` | `ServiceTimeout` (`type: "ISP"`) | Taobao upstream RPC | Transient upstream timeout (observed occasionally on `order/render`) | Retry with exponential backoff (up to 2–3 attempts) for read-only calls and idempotent `order/create` |

---

## 3. Production Integration Best Practices

1. **Centralize Token Ownership**: Only one token pair is valid per `seller_id` at any time. Store and proactively refresh tokens from a single credential coordinator so worker instances never race and invalidate each other.
2. **Enforce Strict Idempotency on Order Creation**: Always generate a unique alphanumeric `outer_purchase_id` per business order. On timeout or network failure, retry with the **same** `outer_purchase_id` and reconcile via `orders/query?outer_purchase_id=...` before creating a new ID.
3. **Always Render Before Creating**: Never compute order totals solely from `traffic/item/search` or `traffic/item/get`. Always run `product/get` (verify `status == "active"`, stock, and `begin_amount`) followed by `order/render` (verify `unavailable_sku_list == []` and read `total_real_pay_price.amount`).
4. **Sanitize Logs, Keep Trace IDs**: Always redact `Authorization` headers and `refresh_token` in logs while retaining `request_id`, `_trace_id_`, and `cf-ray` response headers for support diagnostics.
