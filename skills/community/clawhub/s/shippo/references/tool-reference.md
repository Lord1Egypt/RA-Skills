<!--
  ⚠️  DO NOT EDIT, auto-generated from skills/shippo/references/tool-reference.md by scripts/build-clawhub-bundle.js
  Edits here will be overwritten on the next sync.
  To change this content, edit the canonical source and re-run the sync script.
-->

# Shippo MCP Operation Reference

Reference for the Shippo operations callable through the hosted MCP server, grouped by category. Includes required/optional parameters, data types, and async behavior.

**How these are invoked:** the server exposes a 4-tool meta-API (`shippo_list_tools`, `shippo_describe_tool`, `shippo_read_execute_tool`, `shippo_write_execute_tool`). The names below (e.g. `CreateShipment`, `ValidateAddress`, `GetTrack`) are operation names you pass to `shippo_read_execute_tool` (reads) or `shippo_write_execute_tool` (writes), not standalone MCP tools. See the `shippo-best-practices` skill for the discover-then-execute pattern.

**Data type note:** Dimensions (length, width, height) and weight values must be passed as **strings**, not numbers (e.g., `"12"` not `12`). This applies to parcels, customs items, and all weight/dimension fields.

**Parameter naming note:** Parameter names are **case-sensitive**, and the by-id operations use the exact spelling returned by `shippo_describe_tool` -- mostly PascalCase (`ShipmentId`, `OrderId`, `TransactionId`, `BatchId`, `CarrierAccountId`), with a few exceptions (`webhookId`, and v2 address operations use `address_id`). Body and query fields are snake_case. When unsure, call `shippo_describe_tool` first rather than guessing a casing.

---

## Addresses

### `CreateAddress`
Store a new address in the address book using v2 field names. The response is the stored record (`id`, `address`, `created_at`, `updated_at`), not validation results; call `ValidateAddress` to validate.
- **Required:** `name` (string), `address_line_1` (string), `country_code` (string, ISO 3166-1 alpha-2)
- **Optional:** `address_line_2` (string), `city_locality` (string), `state_province` (string), `postal_code` (string), `phone` (string), `email` (string), `organization` (string), `address_type` (string: `unknown`, `residential`, `commercial`, `po_box`, `military`)

### `ValidateAddress`
Validate a US or international address by its fields using v2 field names. Returns validation results plus a recommended address.
- **Required:** `address_line_1` (string), `country_code` (string, ISO 3166-1 alpha-2)
- **US needs:** `state_province` + `city_locality` + `address_line_1`, **or** `address_line_1` + `postal_code`
- **International needs:** `city_locality` + `address_line_1`
- **Optional:** `city_locality` (string), `state_province` (string), `postal_code` (string), `address_line_2` (string), `organization` (string), `name` (string)

### `ParseAddress`
Parse a freeform address string into structured components. Returns v2 field names (`address_line_1`, `address_line_2`, `city_locality`, `state_province`, `postal_code`, `country_code`, plus `phone` and `email`).
- **Required:** `address` (string, freeform address text)

### `ValidateAddressByID` (legacy)
Validate an existing address by object ID using v1 field names.
- **Required:** `AddressId` (string)

### `GetAddress`
Retrieve a previously created address by ID.
- **Required:** `address_id` (string)

### `ListAddresses`
List all stored addresses. Supports pagination.
- **Optional:** `search` (string), `offset` (integer, default 0), `limit` (integer, default 30)

### `UpdateAddress`
Update a stored address-book entry using v2 field names.
- **Required:** `address_id` (string), `name` (string), `address_line_1` (string), `country_code` (string)
- **Optional:** `address_line_2`, `city_locality`, `state_province`, `postal_code`, `organization`, `phone`, `email`, `address_type`

### `DeleteAddress`
Delete a stored address-book entry.
- **Required:** `address_id` (string)

---

## Shipments

### `CreateShipment`
Create a new shipment and retrieve available rates. **Async:** if `async` is true (default), returns immediately and rates must be polled via `GetShipment` or `ListShipmentRates`.
- **Required:** `address_from` (inline object, v1 field names), `address_to` (inline object, v1 field names), `parcels` (array of inline parcel objects; object_id strings are not accepted)
- **Optional:** `customs_declaration` (inline customs declaration object; the MCP schema validates it as an object, not an object_id string), `extra` (object, for signature, insurance, etc.), `metadata` (string), `async` (boolean, default true), `carrier_accounts` (array of carrier account IDs to filter rates), `address_return` (inline object, v1 field names), `shipment_date` (string, ISO 8601)
- **Note:** Inline address objects use v1 names: `name`, `street1`, `city`, `state`, `zip`, `country`

### `GetShipment`
Retrieve a shipment by ID. Use to poll for rates after async creation.
- **Required:** `ShipmentId` (string)

### `ListShipments`
List all shipments. Supports pagination.
- **Optional:** `page` (integer), `results` (integer, page size), `page_token` (string), `object_created_gt` / `object_created_gte` / `object_created_lt` / `object_created_lte` (string, ISO 8601 UTC)

### `ListShipmentRates`
Retrieve rates for an existing shipment by ID.
- **Required:** `ShipmentId` (string)

---

## Rates

### `GetRate`
Retrieve a specific rate by ID.
- **Required:** `RateId` (string)

### `ListShipmentRatesByCurrencyCode`
Retrieve shipment rates filtered to a specific currency.
- **Required:** `ShipmentId` (string), `CurrencyCode` (string, ISO 4217 e.g., `USD`)
- **Optional:** `page` (integer), `results` (integer)

### `CreateLiveRate`
Generate live rates for a checkout flow with line items and address.
- **Required:** `address_to` (object), `line_items` (array)
- **Optional:** `address_from` (object), `parcel` (inline parcel object)

### `GetDefaultParcelTemplate`
Show the current default parcel template for checkout rates. No parameters.

### `DeleteDefaultParcelTemplate`
Clear the current default parcel template. No parameters.

### `UpdateDefaultParcelTemplate`
Update the default parcel template for checkout rates.
- **Parameter:** `object_id` (string, the object_id of a user parcel template from `ListUserParcelTemplates`)

---

## Transactions (Labels)

### `CreateTransaction`
Purchase a shipping label from an existing rate. **Async:** returns immediately with status `QUEUED`; poll via `GetTransaction` until status is `SUCCESS` or `ERROR`.
- **Required:** `rate` (string, rate object_id)
- **Optional:** `label_file_type` (string, e.g., `PDF_4x6`, `PNG`, `ZPLII`), `async` (boolean, default true), `metadata` (string), `order` (string, order object_id)
- **Response includes:** `label_url`, `tracking_number`, `tracking_url_provider` when status is `SUCCESS`

### `GetTransaction`
Retrieve a transaction (label) by ID. Use to poll async label purchases.
- **Required:** `TransactionId` (string)

### `ListTransactions`
List all transactions. Supports filtering and pagination.
- **Optional:** `page` (integer), `results` (integer), `object_status` (string), `tracking_status` (string), `rate` (string), `object_created_gt` / `object_created_gte` / `object_created_lt` / `object_created_lte` (string, ISO 8601 UTC). On large accounts, set one lower bound such as `object_created_gte`.

---

## Tracking

### `GetTrack`
Get current tracking status for a carrier + tracking number.
- **Required:** `Carrier` (string, carrier token e.g., `usps`, `ups`, `fedex`, `dhl_express`), `TrackingNumber` (string)

### `CreateTrack`
Register a shipment for tracking webhook notifications.
- **Required:** `carrier` (string), `tracking_number` (string)
- **Optional:** `metadata` (string)

---

## Batches

### `CreateBatch`
Create a new batch of shipments. **Async:** returns immediately with status `VALIDATING`; poll via `GetBatch` until status is `VALID` or `INVALID`.
- **Required:** `default_carrier_account` (string, carrier account ID), `default_servicelevel_token` (string), `batch_shipments` (array of batch shipment objects)
- **Optional:** `label_filetype` (string), `metadata` (string)
- **Each batch shipment object requires:** `shipment` (object with `address_from`, `address_to`, `parcels`, and optionally `customs_declaration`)
- **Each batch shipment object optionally takes:** `carrier_account` (string) and `servicelevel_token` (string), which override the batch defaults, and `metadata` (string; set it to map each label back to its order)

### `GetBatch`
Retrieve a batch by ID. Includes status and per-shipment results.
- **Required:** `BatchId` (string)
- **Optional:** `object_results` (string) filters `batch_shipments` by per-shipment result -- e.g. `creation_failed`, `creation_succeeded`, `purchase_failed`, `purchase_succeeded` -- to pull just the failed shipments out of a large batch. `page` (integer) and `results` (integer, max 100, default 100) page through `batch_shipments`.
- On `INVALID`, the actionable validation errors are the per-shipment `batch_shipments[].messages`; the batch-level `errors` array collects the same failures in one place.

### `PurchaseBatch`
Purchase labels for all valid shipments in a batch. **Async:** triggers purchase; poll `GetBatch` until status is `PURCHASED`.
- **Required:** `BatchId` (string)
- **Retrieving labels:** a purchased batch does not put each label URL inline on the batch. Each `batch_shipments[].transaction` is a Transaction object_id; call `GetTransaction` on it for that shipment's `label_url` and `tracking_number`. The batch-level `label_url` is a merged multi-label PDF (up to 100 labels per file) that cannot be split per order.

### `AddShipmentsToBatch`
Add shipments to an existing batch (before purchase only).
- **Required:** `BatchId` (string), `body` (raw JSON array of batch shipment objects, at most 50 per call; do not wrap it in an object)

### `RemoveShipmentsFromBatch`
Remove shipments from an existing batch (before purchase only).
- **Required:** `BatchId` (string), `body` (raw JSON array of batch-shipment object_id strings from `batch_shipments[].object_id`, not shipment object_ids)

---

## Customs

### `CreateCustomsDeclaration`
Create a customs declaration for international shipments. Stores a reusable declaration only: on the hosted MCP, `CreateShipment` and `CreateBatch` take the declaration inline and do not accept its object_id.
- **Required:** `certify` (boolean, must be true), `certify_signer` (string), `contents_type` (string), `non_delivery_option` (string), `items` (array of inline customs item objects, each with `description`, `quantity`, `net_weight`, `mass_unit`, `value_amount`, `value_currency`, `origin_country`)
- **Optional:** `contents_explanation` (string, required if contents_type is OTHER), `exporter_reference` (string), `importer_reference` (string), `invoice` (string), `license` (string), `certificate` (string), `notes` (string), `eel_pfc` (string), `aes_itn` (string, required if `eel_pfc` is `AES_ITN`), `incoterm` (string), `b13a_filing_option` (string), `b13a_number` (string, must be provided if and only if `b13a_filing_option` is provided), `address_importer` (inline object, v1 address field names), `exporter_identification` (object: `eori_number`, and `tax_id` with `number` and `type` `EIN`, `VAT`, `IOSS`, or `ARN`), `duties_payor` (object: `type` `SENDER`, `RECIPIENT`, or `THIRD_PARTY`, `account`, `address`; FedEx only), `is_vat_collected` (boolean), `disclaimer` (string; FedEx max 554 characters), `commercial_invoice` (boolean), `metadata` (string)

### `GetCustomsDeclaration`
Retrieve a customs declaration by ID.
- **Required:** `CustomsDeclarationId` (string)

### `ListCustomsDeclarations`
List all customs declarations. Supports pagination.
- **Optional:** `page` (integer), `results` (integer)

### `CreateCustomsItem`
Create a customs item (individual line item within a declaration). Stores a reusable item only: `CreateCustomsDeclaration` and the inline `customs_declaration` take items as inline objects, not object_ids.
- **Required:** `description` (string), `quantity` (integer), `net_weight` (string), `mass_unit` (string), `value_amount` (string), `value_currency` (string), `origin_country` (string)
- **Optional:** `tariff_number` (string), `hs_code` (string, used when `tariff_number` is not provided; if both are sent, `tariff_number` is used), `sku_code` (string), `eccn_ear99` (string), `metadata` (string)

### `GetCustomsItem`
Retrieve a customs item by ID.
- **Required:** `CustomsItemId` (string)

### `ListCustomsItems`
List all customs items. Supports pagination.
- **Optional:** `page` (integer), `results` (integer)

---

## Manifests

### `CreateManifest`
Create an end-of-day manifest (SCAN form) for carrier pickup. **Async:** returns with status `QUEUED`; poll via `GetManifest`.
- **Required:** `carrier_account` (string, carrier account ID), `shipment_date` (string, ISO 8601 date), `address_from` (inline object, v1 field names)
- **Optional:** `transactions` (array of transaction IDs; if omitted, includes all eligible), `async` (boolean)

### `GetManifest`
Retrieve a manifest by ID.
- **Required:** `ManifestId` (string)

### `ListManifests`
List all manifests. Supports pagination.
- **Optional:** `page` (integer), `results` (integer)

---

## Parcels

### `CreateParcel`
Create a new parcel object.
- **Required:** `weight` (string), `mass_unit` (string: `lb`, `kg`, `g`, `oz`), plus EITHER `length`, `width`, `height` (strings) with `distance_unit` (string: `in`, `cm`, `ft`, `m`, `mm`, `yd`) OR a carrier `template` (string, carrier parcel template token)
- **Optional:** `metadata` (string), `extra` (object)

### `GetParcel`
Retrieve an existing parcel by ID.
- **Required:** `ParcelId` (string)

### `ListParcels`
List all parcels. Supports pagination.
- **Optional:** `page` (integer), `results` (integer)

---

## Parcel Templates

### `ListCarrierParcelTemplates`
List all carrier-provided parcel templates (e.g., USPS Flat Rate). Filterable by carrier.
- **Optional:** `carrier` (string, carrier token), `include` (string)

### `GetCarrierParcelTemplate`
Retrieve a specific carrier parcel template.
- **Required:** `CarrierParcelTemplateToken` (string)

### `ListUserParcelTemplates`
List all user-created parcel templates. No required parameters.

### `CreateUserParcelTemplate`
Create a new user parcel template.
- **Required (custom template):** `name` (string), `length` (string), `width` (string), `height` (string), `distance_unit` (string: `cm`, `in`, `ft`, `m`, `mm`, `yd`)
- **Or (carrier template):** `template` (string, carrier parcel template token) in place of `name`, the dimensions and `distance_unit`
- **Optional:** `weight` (string), `weight_unit` (string: `g`, `kg`, `lb`, `oz`)

### `GetUserParcelTemplate`
Retrieve a user parcel template by ID.
- **Required:** `UserParcelTemplateObjectId` (string)

### `UpdateUserParcelTemplate`
Update an existing user parcel template.
- **Required:** `UserParcelTemplateObjectId` (string), `name` (string), `length` (string), `width` (string), `height` (string), `distance_unit` (string)
- **Optional:** `weight` (string), `weight_unit` (string)

### `DeleteUserParcelTemplate`
Delete a user parcel template.
- **Required:** `UserParcelTemplateObjectId` (string)

---

## Carrier Accounts

### `ListCarrierAccounts`
List all carrier accounts. Supports pagination and filtering.
- **Optional:** `page` (integer), `results` (integer), `carrier` (string), `account_id` (string), `service_levels` (boolean, adds each account's service levels)

### `CreateCarrierAccount`
Create a new carrier account.
- **Required:** `carrier` (string), `account_id` (string), `parameters` (object, carrier-specific)
- **Optional:** `metadata` (string), `active` (boolean), `test` (boolean)

### `GetCarrierAccount`
Retrieve a carrier account by ID.
- **Required:** `CarrierAccountId` (string)

### `UpdateCarrierAccount`
Update a carrier account.
- **Required:** `CarrierAccountId` (string), `carrier` (string), `account_id` (string) (`carrier` and `account_id` cannot be updated)
- **Optional:** `parameters` (object), `active` (boolean)

### `GetCarrierRegistrationStatus`
Get carrier registration status.
- **Required:** `carrier` (string)

### `InitiateOauth2Signin`
Connect a carrier account using OAuth 2.0.
- **Required:** `CarrierAccountObjectId` (string), `redirect_uri` (string)
- **Optional:** `state` (string, a random value echoed back to guard against CSRF)

---

## Orders

### `CreateOrder`
Create a new order.
- **Required:** `to_address` (object), `placed_at` (string, ISO 8601)
- **Optional:** `line_items` (array), `order_number` (string), `order_status` (string), `shipping_cost` (string), `shipping_cost_currency` (string), `from_address` (object), `weight` (string), `weight_unit` (string), `notes` (string), `shipping_method` (string), `subtotal_price` (string), `total_price` (string), `total_tax` (string), `currency` (string)

### `GetOrder`
Retrieve an order by ID.
- **Required:** `OrderId` (string)

### `ListOrders`
List all orders. Supports pagination.
- **Optional:** `page` (integer), `results` (integer), `order_status` (array of strings), `shop_app` (string), `start_date` / `end_date` (string, ISO 8601 UTC, filtered on `placed_at`)

### Packing slip (known gap)
There is no packing-slip tool in the catalog. To retrieve a packing slip for an order, fall back to the REST API: `GET /orders/{order_id}/packingslip/` (returns a `slip_url` that expires after 24 hours).

---

## Refunds

### `CreateRefund`
Create a refund (void a label). Refund requests must be submitted within 90 days of label purchase and are subject to the carrier's policies.
- **Required:** `transaction` (string, transaction object_id)
- **Optional:** `async` (boolean)

### `GetRefund`
Retrieve a refund by ID.
- **Required:** `RefundId` (string)

### `ListRefunds`
List all refunds. No parameters.

---

## Pickups

### `CreatePickup`
Schedule a carrier pickup.
- **Required:** `carrier_account` (string), `location` (object with address and building info), `transactions` (array of transaction IDs), `requested_start_time` (string, ISO 8601), `requested_end_time` (string, ISO 8601)
- **Optional:** `metadata` (string)

---

## Service Groups

### `ListServiceGroups`
List all service groups. No required parameters.

### `CreateServiceGroup`
Create a new service group.
- **Required:** `name` (string), `description` (string), `type` (string: `LIVE_RATE`, `FLAT_RATE`, `FREE_SHIPPING`), `service_levels` (array)
- **Conditionally required:** `flat_rate` and `flat_rate_currency` for `FLAT_RATE` and `LIVE_RATE`; `free_shipping_threshold_min` and `free_shipping_threshold_currency` for `FREE_SHIPPING`
- **Optional:** `rate_adjustment` (integer)
- **Each `service_levels` entry:** `service_level_token` and `account_object_id`, taken from `ListCarrierAccounts` with `service_levels` set to true. An entry with an unrecognized token is silently dropped, so check the response.

### `UpdateServiceGroup`
Update an existing service group.
- **Required:** `object_id` (string, in the request body, verbatim from `ListServiceGroups`), `name` (string), `description` (string), `type` (string: `LIVE_RATE`, `FLAT_RATE`, `FREE_SHIPPING`), `service_levels` (array, replaces the existing set), `is_active` (boolean; only `true` is accepted, use `DeleteServiceGroup` to remove a group)
- **Conditionally required:** `flat_rate` and `flat_rate_currency` for `FLAT_RATE` and `LIVE_RATE`; `free_shipping_threshold_min` and `free_shipping_threshold_currency` for `FREE_SHIPPING`
- **Optional:** `rate_adjustment` (integer)
- **Each `service_levels` entry:** `service_level_token` and `account_object_id`, taken from `ListCarrierAccounts` with `service_levels` set to true. An entry with an unrecognized token is silently dropped, so check the response.

### `DeleteServiceGroup`
Delete a service group.
- **Required:** `ServiceGroupId` (string)

---

## Webhooks

### `createWebhook`
Create a new webhook subscription.
- **Required:** `url` (string), `event` (string, e.g., `track_updated`, `transaction_created`, `batch_created`)
- **Optional:** `is_test` (boolean), `active` (boolean)

### `getWebhook`
Retrieve a specific webhook.
- **Required:** `webhookId` (string)

### `listWebhooks`
List all webhooks. No required parameters.

### `updateWebhook`
Update an existing webhook.
- **Required:** `webhookId` (string), `url` (string), `event` (string)
- **Optional:** `is_test` (boolean), `active` (boolean)

### `deleteWebhook`
Delete a webhook.
- **Required:** `webhookId` (string)

---

## Shippo Accounts

### `ListShippoAccounts`
List all Shippo accounts. Supports pagination.
- **Optional:** `page` (integer), `results` (integer)

### `CreateShippoAccount`
Create a Shippo account.
- **Required:** `email` (string), `first_name` (string), `last_name` (string), `company_name` (string)

### `GetShippoAccount`
Retrieve a Shippo account.
- **Required:** `ShippoAccountId` (string)

### `UpdateShippoAccount`
Update a Shippo account.
- **Required:** `ShippoAccountId` (string), `email` (string), `first_name` (string), `last_name` (string), `company_name` (string)

---

## Async Tools Summary

These tools return immediately and require polling to get final results:

| Tool | Initial Status | Poll With | Final Status |
|---|---|---|---|
| `CreateShipment` (async=true) | `WAITING` or `QUEUED` | `GetShipment` | `SUCCESS` (rates populated) |
| `CreateTransaction` | `QUEUED` | `GetTransaction` | `SUCCESS` or `ERROR` |
| `CreateBatch` | `VALIDATING` | `GetBatch` | `VALID` or `INVALID` |
| `PurchaseBatch` | `PURCHASING` | `GetBatch` | `PURCHASED` |
| `CreateManifest` | `QUEUED` | `GetManifest` | `SUCCESS` or `ERROR` |
| `CreateRefund` (async=true) | `QUEUED` | `GetRefund` | `SUCCESS` or `ERROR` (may sit in `PENDING` for up to 14 days) |
