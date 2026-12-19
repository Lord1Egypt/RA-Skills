# Endpoint Reference & Verified Request Templates

- **Base URL**: `https://ecommerce-api.shanjing-inc.com`
- **Standard Headers**:
  - `Authorization: Bearer <ACCESS_TOKEN>` (required on all `/rest/taobao/*` routes)
  - `Accept: application/json`
  - `User-Agent: <standard client UA, e.g. curl/8.5.0 or MyApp/1.0>` (avoids Cloudflare Error 1010)
  - `Content-Type: application/json` on JSON `POST` routes

---

## Endpoint Summary

> **Route convention**: All business forwarding routes use the `/rest/taobao/*` prefix.

| Group | Operation | Method & Path | Side Effect |
| :--- | :--- | :--- | :--- |
| Auth | Refresh Token (recommended) | `POST /auth/token/refresh` | Rotates & overwrites stored token |
| Auth | Refresh Token (with old Bearer) | `GET /rest/taobao/auth/token/refresh` | Rotates & overwrites stored token |
| Product | Keyword Search | `GET /rest/taobao/traffic/item/search` | Read-only |
| Product | Item Detail & SKUs | `GET /rest/taobao/traffic/item/get` | Read-only |
| Product | Upload Image (for image search) | `POST /rest/taobao/upload/image` | Uploads asset |
| Product | Image Search | `GET /rest/taobao/traffic/item/imgsearch` | Read-only |
| Order | Product Match (`mp_id`/`mp_skuId`) | `GET /rest/taobao/product/get` | Read-only (required before order) |
| Order | Order Render (dry-run pricing) | `POST /rest/taobao/purchase/order/render` | Read-only |
| Order | Create Purchase Order | `POST /rest/taobao/purchase/order/create` | **WRITE (real production order)** |
| Order | Query Purchase Orders | `GET /rest/taobao/purchase/orders/query` | Read-only |
| Order | Async Cancel Order | `POST /rest/taobao/purchase/order/asyn/cancel` | **WRITE (async cancellation)** |

---

## 1. Product Endpoints

### 1.1 Keyword Search (`GET /rest/taobao/traffic/item/search`)

- **Query Parameters**:
  - `keyword` (`string`, recommended: Chinese search term, or supply `shop_id`)
  - `shop_id` (`number`, optional)
  - `page_no` (`number`, default `1`), `page_size` (`number`, default `10`, max `20`)
  - `sort` (`string`, optional: `PRICE_ASC` | `PRICE_DESC` | `SALE_QTY_ASC` | `SALE_QTY_DESC`)
  - `language` (`string`, optional: `en|vi|ru|ko|ja` — requires separate Taobao translation permission)
  - `filters` (`array[string]`, optional: e.g. `min_price:2000` [fen], `max_price:10000`, `24shipping`, `48shipping`, `no_reason_return_7d`)
  - `excludeFilters` (`array[string]`, optional: `used_item`, `customized_item`, `offline_seller_item`)
  - `include_tags` (`array[string]`, optional)
- **Verified Response Fields** (top-level `code: "0"`):
  - `data.data[].item_id` (integer Taobao item ID)
  - `data.data[].title`, `price` (**string in CNY yuan**), `coupon_price` (CNY yuan), `inventory`, `shop_name`, `main_image_url`, `mi_id`, `taoworld_url`

```bash
curl -G 'https://ecommerce-api.shanjing-inc.com/rest/taobao/traffic/item/search' \
  -H 'Authorization: Bearer <ACCESS_TOKEN>' \
  -H 'Accept: application/json' \
  --data-urlencode 'keyword=帽子' \
  --data-urlencode 'page_no=1' \
  --data-urlencode 'page_size=5'
```

### 1.2 Item Detail (`GET /rest/taobao/traffic/item/get`)

- **Query Parameters**:
  - `item_resource` (**required**, `string`, pass `taobao`)
  - `item_id` (**required**, `string`, Taobao item ID)
  - `language` (optional), `include_tags` (optional)
- **Verified Response Fields** (all prices in **CNY fen**):
  - `data.item_id`, `title`, `shop_id`, `shop_name`, `price`, `promotion_price`, `coupon_price`
  - `data.sku_list[]`: `sku_id` (`0` when item has no SKUs), `quantity`, `price`, `promotion_price`, `coupon_price`, `pic_url`, `properties[]`

```bash
curl -G 'https://ecommerce-api.shanjing-inc.com/rest/taobao/traffic/item/get' \
  -H 'Authorization: Bearer <ACCESS_TOKEN>' \
  --data-urlencode 'item_resource=taobao' \
  --data-urlencode 'item_id=<TAOBAO_ITEM_ID>'
```

### 1.3 Image Upload & Image Search

- **Upload Image**: `POST /rest/taobao/upload/image` (`Content-Type: multipart/form-data`, required field `image_base64` for jpg/jpeg/png/webp up to 3 MB; returns `data.imageId`).
- **Image Search**: `GET /rest/taobao/traffic/item/imgsearch` (`image_id` preferred, or `pic_url`; optional `language`, `filters`, `excludeFilters`, `include_tags`; returns up to 100 items, no pagination).

---

## 2. Ordering Lifecycle Endpoints

### 2.1 Product Match (`GET /rest/taobao/product/get`)

- **Query Parameters**:
  - `item_id` (**required**, `string`, Taobao item ID)
  - `item_source_market` (optional: pass `CBU_MARKET` for 1688; **omit for Taobao/Tmall**)
- **Verified Response Fields** (note mixed snake_case and camelCase):
  - `data.mp_id` (integer, product ID used for ordering)
  - `data.status` (e.g. `"active"`), `begin_amount` (minimum order quantity; `0` means 1), `quantity`, `price`, `promotion_price`, `coupon_price` (fen)
  - `data.sku_list[]`: `sku_id`, **`mp_skuId`** (integer, SKU ID used for ordering), `quantity`, `price`, `promotion_price`, `coupon_price`, **`postFee`** (reference domestic shipping to Shenzhen, fen), `status`

```bash
curl -G 'https://ecommerce-api.shanjing-inc.com/rest/taobao/product/get' \
  -H 'Authorization: Bearer <ACCESS_TOKEN>' \
  --data-urlencode 'item_id=<TAOBAO_ITEM_ID>'
```

### 2.2 Order Render / Dry-Run (`POST /rest/taobao/purchase/order/render`, Read-only)

- **Verified Request Body Fields**:
  - `need_supplychain_service` (`boolean`): `false` for domestic China warehouse fulfillment; `true` for cross-border supply-chain service
  - `render_item_List` (`string`, **capital `L`**, JSON array string): each element has `itemId` (`mp_id`), `skuId` (`mp_skuId`), `quantity` (string, e.g. `"1"`); include `chooseSupplychainServices` only for cross-border fulfillment
  - `warehouse_address` (**`string`, JSON object string**): required when `need_supplychain_service` is `false`
  - `receiver_address` (**`string`, JSON object string**): required
- **Address JSON String Inner Keys**:
  - `country`, `state`, `city`, `district`, `address`, `name`, **`mobile_phone`** (required, or `phone`), `zip` (for Brazil addresses, `district` and `tax_id` are also required)

```json
{
  "need_supplychain_service": false,
  "render_item_List": "[{\"itemId\": 4096614344995294, \"skuId\": 30347697123806, \"quantity\": \"1\"}]",
  "warehouse_address": "{\"country\":\"中国\",\"state\":\"浙江省\",\"city\":\"杭州市\",\"district\":\"余杭区\",\"address\":\"文一西路969号测试仓\",\"name\":\"Test Recipient\",\"mobile_phone\":\"13800138000\",\"zip\":\"311121\"}",
  "receiver_address": "{\"country\":\"中国\",\"state\":\"浙江省\",\"city\":\"杭州市\",\"district\":\"余杭区\",\"address\":\"文一西路969号测试仓\",\"name\":\"Test Recipient\",\"mobile_phone\":\"13800138000\",\"zip\":\"311121\"}"
}
```

- **Verified Response Fields**:
  - `result.success` (`boolean`)
  - `result.data.unavailable_sku_list` (empty array means purchasable; otherwise lists rejection reasons)
  - `result.data.total_real_pay_price`: `{ "amount": 7110, "currency": "CNY" }` (exact payable total in fen)
  - `result.data.render_item_list[].mainland_shipping_fee`: `{ "amount": 0, "currency": "CNY" }` (domestic shipping in fen)

### 2.3 Create Purchase Order (`POST /rest/taobao/purchase/order/create`, WRITE)

- **Verified Request Body Fields**:
  - `outer_purchase_id` (**required**, `string`, caller-generated unique idempotency key, alphanumeric only)
  - `purchase_amount` (**required**, `number`, in fen — use `render`'s `total_real_pay_price.amount`)
  - `order_line_list` (**required**, `string`, JSON array string): elements with `itemId` (`mp_id`), `skuId` (`mp_skuId`), `orderLineNo` (string), `quantity` (string), `price` (fen), `currency` (e.g. `"CNY"`), `title`, `orderRemark`
  - `receiver` (**required**, **`string`, JSON object string**; must include `country`, `state`, `city`, `name`, `mobile_phone`; Brazil also requires `taxId`)
  - `warehouse_address_info` (**required** for domestic warehouse fulfillment, **`string`, JSON object string**)
  - `channel_order_type` (optional: `PANAMA` default guide channel / `PANAMA_DG` sourcing channel)
  - `support_partial_success` (optional, `boolean`, default `false`)
  - `seller_order_number`, `order_source`, `order_remark` (max 50 chars), `need_sys_retry` (optional)
  - **DO NOT SEND**: `need_supply_chain_service` (unsupported)

```json
{
  "outer_purchase_id": "PO20261126000001",
  "purchase_amount": 7110,
  "order_line_list": "[{\"itemId\":4096614344995294,\"skuId\":30347697123806,\"orderLineNo\":\"1\",\"quantity\":\"1\",\"price\":7110,\"currency\":\"CNY\",\"title\":\"Item Title\",\"orderRemark\":\"\"}]",
  "receiver": "{\"country\":\"中国\",\"state\":\"浙江省\",\"city\":\"杭州市\",\"district\":\"余杭区\",\"address\":\"文一西路969号测试仓\",\"name\":\"Test Recipient\",\"mobile_phone\":\"13800138000\",\"zip\":\"311121\"}",
  "warehouse_address_info": "{\"country\":\"中国\",\"state\":\"浙江省\",\"city\":\"杭州市\",\"district\":\"余杭区\",\"address\":\"文一西路969号测试仓\",\"name\":\"Test Recipient\",\"mobile_phone\":\"13800138000\",\"zip\":\"311121\"}",
  "channel_order_type": "PANAMA",
  "support_partial_success": false,
  "order_remark": "Order note"
}
```

- **Verified Response Fields**:
  - `data.outer_purchase_id`, `data.payment_url` (`https://distributor.taobao.global/apps/order/list`)
  - `data.order_list[].purchase_id` (integer master order ID), `estimate_amount` (fen), `estimate_currency`
  - `data.order_list[].order_line_list[].sub_purchase_order_id` (integer sub-order ID)

### 2.4 Query Orders (`GET /rest/taobao/purchase/orders/query`, Read-only)

- **Query Parameters** (if `outer_purchase_id` is omitted, provide time range and pagination):
  - `outer_purchase_id` (`string`) or `purchase_ids` (`array[string]`)
  - `status`: `BULIDING` *(exact upstream spelling)* | `WAIT_BUYER_P` | `WAIT_SELLER_SEND_GOODS` | `WAIT_BUYER_CONFIRM_GOODS` | `TRADE_CLOSED`
  - `modify_time_start` / `modify_time_end` (epoch ms), `page_no`, `page_size`, `sort_type` (`ASC` | `DESC`)
- **Verified Response Fields**:
  - `data.results_total`, `data.purchase_orders[]`: `purchase_id`, `outer_purchase_id`, `status`, `purchase_amount` (actual payable amount in fen), `domestic_post_fee`, `sub_purchase_orders[].sub_purchase_order_id`, `alipay_pay_order_no`, `purchase_order_outer_id`.

### 2.5 Async Cancel Order (`POST /rest/taobao/purchase/order/asyn/cancel`, WRITE)

- **Body Fields**:
  - `purchase_id` (**required**, `string`, master order ID)
  - `cancel_reason` (**required**, `string`)
  - `sub_purchase_orderId_list` (optional, `array[string]`, **exact casing `orderId`**; omit/empty cancels master order, non-empty cancels specified sub-orders)
  - `cancel_remark` (optional, `string`)
- **Note**: Asynchronous operation — poll `orders/query` to verify final `TRADE_CLOSED` status.

---

## 3. Token Refresh

- **Recommended unauthenticated refresh**:
  ```bash
  curl -X POST 'https://ecommerce-api.shanjing-inc.com/auth/token/refresh' \
    -H 'Content-Type: application/json' \
    -d '{"refresh_token": "<REFRESH_TOKEN>"}'
  ```
- **Bearer proxy refresh**: `GET /rest/taobao/auth/token/refresh?refresh_token=<REFRESH_TOKEN>` (requires a still-valid old Bearer token).
- Refreshing immediately replaces the stored token at the gateway; the previous `access_token` is invalidated right away.
