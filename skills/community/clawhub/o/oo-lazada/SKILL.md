---
name: oo-lazada
description: "Lazada (lazada.com). Use this skill for ANY Lazada request — reading, creating, and updating data. Whenever a task involves Lazada, use this skill instead of calling the API directly."
allowed-tools: [Bash(oo *)]
metadata:
  title: "Lazada"
  author: "OOMOL"
  version: "1.0.0"
  services: ["lazada"]
  icon: "https://static.oomol.com/logo/third-party/lazada.png"
---

# Lazada

Operate **Lazada** through your OOMOL-connected account. This skill calls the `lazada` connector with the [oo CLI](https://github.com/oomol-lab/oo-cli); OOMOL injects credentials server-side, so you never handle raw tokens.

## Running an action

Assume the user has already installed the oo CLI, signed in, and connected Lazada. **Do not run `oo auth login` or open the connection URL proactively — just run the action.** Fall back to [First-time setup](#first-time-setup) only when a command actually fails with an auth or connection error.

**1. Inspect the contract** to get the authoritative input/output schema before building a payload:

```bash
oo connector schema "lazada" --action "<action_name>"
```

**2. Run the action** with a JSON payload that matches the input schema:

```bash
oo connector run "lazada" --action "<action_name>" --data '<json>' --json
```

- `--data` takes a JSON object string or `@path/to/file.json`; omit it to send `{}`.
- The response is `{ "data": ..., "meta": { "executionId": "..." } }`; the execution id lives under `meta.executionId`.

Each action is listed below with a one-line description; actions that change state carry a `[write]` or `[destructive]` tag. Before constructing `--data`, fetch the action's live schema with `oo connector schema` to get its authoritative input fields.

## Available actions

- `get_category_attributes` — Retrieve required and optional product attributes for a Lazada leaf category.
- `get_category_tree` — Retrieve the hierarchical Lazada product category tree for a marketplace.
- `get_multiple_order_items` — Retrieve line items for up to 50 Lazada orders in a single request.
- `get_order` — Retrieve details for a single Lazada order by order_id. Buyer fields may be masked unless Data Unmask privileges are approved.
- `get_order_items` — Retrieve all line items belonging to a single Lazada order.
- `get_order_trace` — Query logistics tracking events and milestones for a Lazada order after Ready to Ship.
- `get_package_documents` — Retrieve Air Waybill (AWB) shipping labels or documents for up to 20 Lazada fulfillment packages.
- `get_product` — Retrieve detailed information and child SKUs for a single Lazada product by item_id or seller_sku.
- `get_seller` — Get profile metadata for the connected Lazada seller, including seller ID, shop name, short code, location, and cross-border status.
- `get_shipment_providers` — Query available shipment providers and allocation types before packing Lazada order items.
- `list_orders` — List orders in the connected Lazada store. Requires at least one of created_after or update_after. Buyer fields may be masked unless the app has Data Unmask privileges.
- `list_payout_statuses` — Retrieve seller payout statements and settlement statuses created after a given date.
- `list_products` — List products in the connected Lazada store with status, keyword, SKU, update time, and pagination filters.
- `list_reverse_orders` — List reverse order items (returns, refunds, and cancellations) for the connected Lazada seller.
- `list_transaction_details` — Query seller transaction and fee ledger entries within a date range (up to 180 days).
- `mark_packages_ready_to_ship` — Mark up to 20 packed Lazada fulfillment packages as Ready to Ship (RTS). [write]
- `pack_orders` — Pack pending or repacked Lazada order items into fulfillment packages and retrieve generated package IDs and tracking numbers. [write]
- `update_price_quantity` — Update retail price, promotional sale price, promotional window, and stock quantity for up to 50 Lazada SKUs. [write]
- `update_sellable_stock` — Override sellable inventory quantities for up to 50 Lazada SKUs (single-warehouse or multi-warehouse). Batch sizes up to 20 are recommended. [write]

## Safety

- Untagged actions are reads (get / list / search) — safe to run directly.
- **Actions tagged `[write]` change Lazada state — confirm the exact payload and effect with the user before running.**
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

- **`scope_missing` / `credential_expired` / `app_not_ready` / `app_not_found`** — Lazada is not connected, or the connection expired or lacks a scope. Connect once (auth type: OAuth2) at:

  ```text
  https://console.oomol.com/connections/lazada
  ```

- **`OOMOL_INSUFFICIENT_CREDIT`** — OOMOL billing stop. Recharge at `https://console.oomol.com/billing/token-recharge` before retrying.

- **HTTP 402 without `OOMOL_INSUFFICIENT_CREDIT`** — the third-party account itself has no active plan or credit. Report the provider error message as is; do not ask the user to recharge OOMOL.

## Resources

- Lazada homepage: https://www.lazada.com/
- API documentation: https://open.lazada.com/
