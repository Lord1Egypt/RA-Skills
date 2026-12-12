---
name: oo-tiktok-shop
description: "TikTok Shop (shop.tiktok.com). Use this skill for ANY TikTok Shop request — reading, creating, updating, and deleting data. Whenever a task involves TikTok Shop, use this skill instead of calling the API directly."
allowed-tools: [Bash(oo *)]
metadata:
  title: "TikTok Shop"
  author: "OOMOL"
  version: "1.0.1"
  services: ["tiktok_shop"]
  icon: "https://static.oomol.com/logo/third-party/tiktok_shop.svg"
---

# TikTok Shop

Operate **TikTok Shop** through your OOMOL-connected account. This skill calls the `tiktok_shop` connector with the [oo CLI](https://github.com/oomol-lab/oo-cli); OOMOL injects credentials server-side, so you never handle raw tokens.

## Running an action

Assume the user has already installed the oo CLI, signed in, and connected TikTok Shop. **Do not run `oo auth login` or open the connection URL proactively — just run the action.** Fall back to [First-time setup](#first-time-setup) only when a command actually fails with an auth or connection error.

**1. Inspect the contract** to get the authoritative input/output schema before building a payload:

```bash
oo connector schema "tiktok_shop" --action "<action_name>"
```

**2. Run the action** with a JSON payload that matches the input schema:

```bash
oo connector run "tiktok_shop" --action "<action_name>" --data '<json>' --json
```

- `--data` takes a JSON object string or `@path/to/file.json`; omit it to send `{}`.
- The response is `{ "data": ..., "meta": { "executionId": "..." } }`; the execution id lives under `meta.executionId`.

Each action is listed below with a one-line description; actions that change state carry a `[write]` or `[destructive]` tag. Before constructing `--data`, fetch the action's live schema with `oo connector schema` to get its authoritative input fields.

## Available actions

- `activate_products` — Activate up to 20 deactivated TikTok Shop products to submit them for listing review. [write]
- `approve_cancellation` — Approve a pending buyer-initiated order cancellation request in TikTok Shop. [destructive]
- `approve_return` — Approve a buyer return, refund or replacement request, or offer a partial or returnless refund. [destructive]
- `deactivate_products` — Deactivate up to 20 active TikTok Shop products and hide them from buyers. [destructive]
- `deactivate_promotion_activity` — Deactivate an ongoing or upcoming TikTok Shop promotion activity. [destructive]
- `get_order_price_detail` — Get detailed price, voucher, shipping fee and tax breakdowns for a TikTok Shop order and its line items.
- `get_order_tracking` — Get logistics tracking milestones for a TikTok Shop order.
- `get_orders` — Get details of up to 50 TikTok Shop orders using API 202507, including payment, items and fulfillment information.
- `get_package` — Get details for a TikTok Shop package, including orders, delivery option, handover method and tracking number.
- `get_package_handover_time_slots` — Get pickup and drop-off availability and selectable pickup time slots for a TikTok Shop package.
- `get_package_shipping_document` — Get the downloadable shipping label or packing slip URL for a shipped TikTok Shop package.
- `get_product` — Get a TikTok Shop product, including SKU inventory, prices and audit details. Select either the draft or under-review version when needed.
- `get_promotion_activity` — Get full details and included products for a TikTok Shop promotion activity.
- `get_reject_reasons` — Get the applicable reject reason keys and localized labels for a TikTok Shop return or cancellation request.
- `list_authorized_shops` — List the seller's authorized TikTok Shop stores and their shop ciphers for subsequent product and order calls.
- `list_financial_withdrawals` — List seller financial withdrawal, settlement and payout transactions by type and creation time.
- `list_order_transactions` — Get SKU-level revenue, fee, shipping, tax and settlement transactions for a TikTok Shop order using API 202501.
- `list_shipping_providers` — List supported shipping providers and provider IDs for a warehouse delivery option.
- `list_statement_transactions` — List order, adjustment and reserve transactions inside a TikTok Shop settlement statement using API 202501.
- `list_statements` — List daily settlement statements generated for a TikTok Shop store by time range and payment status.
- `list_unsettled_transactions` — List unsettled order and adjustment transactions with estimated settlement amounts using API 202507.
- `list_warehouse_delivery_options` — List delivery options available for a seller warehouse or assignable directly to a product.
- `list_warehouses` — List seller warehouses for an authorized shop, including warehouse IDs, types and status.
- `partial_edit_product` — Partially edit a TikTok Shop product using API 202509, updating only provided top-level fields such as title, description, images, attributes, package details or SKUs. [write]
- `reject_cancellation` — Reject a pending buyer-initiated order cancellation request using a valid reject reason key. [write]
- `reject_return` — Reject a buyer return, refund or replacement request using API 202606, or offer a partial refund after receiving the package. [write]
- `search_cancellations` — Search TikTok Shop order cancellations using API 202602 by status, order, buyer or time window.
- `search_orders` — Search TikTok Shop orders by creation or update time, status, buyer and warehouse, with cursor pagination.
- `search_packages` — Search TikTok Shop fulfillment packages by status and creation or update time, with cursor pagination.
- `search_products` — Search TikTok Shop products using API 202502, with status, SKU, time, audit and listing filters. Use get_product for complete details.
- `search_promotion_activities` — Search TikTok Shop promotion activities such as discounts, flash sales, shipping discounts and bundle deals.
- `search_returns` — Search TikTok Shop return, refund and replacement requests using API 202602.
- `ship_package` — Arrange shipment for a TikTok Shop package using TikTok Shipping, Seller Shipping or In-store Pickup. [write]
- `update_product_inventory` — Update SKU warehouse inventory quantities for a TikTok Shop product, supporting INCREMENTAL and FULL warehouse modes. [write]
- `update_product_price` — Update SKU prices for an active TikTok Shop product that is not locked in ongoing promotions. [write]

## Safety

- Untagged actions are reads (get / list / search) — safe to run directly.
- **Actions tagged `[write]` change TikTok Shop state — confirm the exact payload and effect with the user before running.**
- **Actions tagged `[destructive]` remove or overwrite data — always confirm the target and get explicit approval first.**

## First-time setup

These are **one-time** steps — do not repeat them on every call. Run a step only when a command fails for the matching reason.

- **`oo: command not found`** — install the oo CLI (other platforms: <https://cli.oomol.com/install-guide.md>):

  ```bash
  curl -fsSL https://cli.oomol.com/install.sh | bash    # macOS / Linux
  ```

  ```powershell
  irm https://cli.oomol.com/install.ps1 | iex           # Windows PowerShell
  ```

- **Not signed in / authentication error** — sign in to your OOMOL account once:

  ```bash
  oo auth login
  ```

- **`scope_missing` / `credential_expired` / `app_not_ready` / `app_not_found`** — TikTok Shop is not connected, or the connection expired or lacks a scope. Connect once (auth type: OAuth2) at:

  ```text
  https://console.oomol.com/connections/tiktok_shop
  ```

- **`OOMOL_INSUFFICIENT_CREDIT`** — OOMOL billing stop. Recharge at `https://console.oomol.com/billing/token-recharge` before retrying.

- **HTTP 402 without `OOMOL_INSUFFICIENT_CREDIT`** — the third-party account itself has no active plan or credit. Report the provider error message as is; do not ask the user to recharge OOMOL.

## Resources

- TikTok Shop homepage: https://shop.tiktok.com/
- API documentation: https://partner.tiktokshop.com/docv2/
