---
name: oo-conta-azul
description: "Conta Azul (contaazul.com). Use this skill for ANY Conta Azul request — reading, creating, updating, and deleting data. Whenever a task involves Conta Azul, use this skill instead of calling the API directly."
allowed-tools: [Bash(oo *)]
metadata:
  title: "Conta Azul"
  author: "OOMOL"
  version: "1.0.0"
  services: ["conta_azul"]
  icon: "https://static.oomol.com/logo/third-party/conta_azul.webp"
---

# Conta Azul

Operate **Conta Azul** through your OOMOL-connected account. This skill calls the `conta_azul` connector with the [oo CLI](https://github.com/oomol-lab/oo-cli); OOMOL injects credentials server-side, so you never handle raw tokens.

## Running an action

Assume the user has already installed the oo CLI, signed in, and connected Conta Azul. **Do not run `oo auth login` or open the connection URL proactively — just run the action.** Fall back to [First-time setup](#first-time-setup) only when a command actually fails with an auth or connection error.

**1. Inspect the contract** to get the authoritative input/output schema before building a payload:

```bash
oo connector schema "conta_azul" --action "<action_name>"
```

**2. Run the action** with a JSON payload that matches the input schema:

```bash
oo connector run "conta_azul" --action "<action_name>" --data '<json>' --json
```

- `--data` takes a JSON object string or `@path/to/file.json`; omit it to send `{}`.
- The response is `{ "data": ..., "meta": { "executionId": "..." } }`; the execution id lives under `meta.executionId`.

Each action is listed below with a one-line description; actions that change state carry a `[write]` or `[destructive]` tag. Before constructing `--data`, fetch the action's live schema with `oo connector schema` to get its authoritative input fields.

## Available actions

- `accept_capture` — Accept a reviewed capture and create its proposed financial event. Already accepted captures do not return a new financial event. [write]
- `activate_people` — Activate up to ten people. [write]
- `cancel_charge` — Cancel charge in Conta Azul. [destructive]
- `create_charge` — Create charge in Conta Azul. [write]
- `create_contract` — Create contract in Conta Azul. [write]
- `create_cost_center` — Create cost center in Conta Azul. [write]
- `create_payable` — Create payable in Conta Azul. [write]
- `create_person` — Create a customer, supplier, or carrier. [write]
- `create_product` — Create product in Conta Azul. [write]
- `create_quote` — Create quote in Conta Azul. [write]
- `create_receivable` — Create receivable in Conta Azul. [write]
- `create_sale` — Create sale in Conta Azul. [write]
- `create_service` — Create a service in the company catalog. [write]
- `create_settlement` — Create settlement in Conta Azul. [write]
- `deactivate_people` — Deactivate up to ten people. [destructive]
- `delete_contract` — Delete contract in Conta Azul. [destructive]
- `delete_people` — Delete the specified people. [destructive]
- `delete_product` — Delete product in Conta Azul. [destructive]
- `delete_quotes` — Delete quotes in Conta Azul. [destructive]
- `delete_sales` — Delete sales in Conta Azul. [destructive]
- `delete_services` — Delete services by their numeric IDs. [destructive]
- `delete_settlement` — Delete settlement in Conta Azul. [destructive]
- `download_charge_pdf` — Download a boleto charge PDF to a temporary URL. Pix and payment-link charges have no PDF.
- `download_invoice` — Download an NF-e XML, or a ZIP containing the invoice and correction letters, to a temporary URL.
- `download_sale_pdf` — Download a sale PDF to a temporary URL.
- `get_account_balance` — Get account balance in Conta Azul.
- `get_capture` — Get extracted data and the proposed financial event for a capture ID.
- `get_charge` — Get charge in Conta Azul.
- `get_connected_company` — Get the company associated with the current OAuth connection.
- `get_contract` — Get contract in Conta Azul.
- `get_default_categories` — Get default categories in Conta Azul.
- `get_document_capture_result` — Check document extraction and return its capture IDs. A completed document may have no captures. Fetch each capture to review it before acceptance.
- `get_financial_category` — Get financial category in Conta Azul.
- `get_installment` — Get installment in Conta Azul.
- `get_next_contract_number` — Get next contract number in Conta Azul.
- `get_next_sale_number` — Get next sale number in Conta Azul.
- `get_person` — Get a person's complete details by ID.
- `get_product` — Get product in Conta Azul.
- `get_quote` — Get quote in Conta Azul.
- `get_sale` — Get sale in Conta Azul.
- `get_service` — Get a service by ID.
- `get_settlement` — Get settlement in Conta Azul.
- `link_invoices_to_manifest` — Link invoices to manifest in Conta Azul. [write]
- `list_capture_statuses` — Get processing statuses for up to twenty uploaded documents.
- `list_cest_codes` — List cest codes in Conta Azul.
- `list_contracts` — List contracts in Conta Azul.
- `list_cost_centers` — List cost centers in Conta Azul.
- `list_ecommerce_brands` — List ecommerce brands in Conta Azul.
- `list_ecommerce_categories` — List ecommerce categories in Conta Azul.
- `list_financial_accounts` — List financial accounts in Conta Azul.
- `list_financial_categories` — List financial categories in Conta Azul.
- `list_financial_changes` — List financial changes in Conta Azul.
- `list_income_statement_categories` — List income statement categories in Conta Azul.
- `list_installments` — List installments in Conta Azul.
- `list_invoices` — List invoices in Conta Azul.
- `list_ncm_codes` — List ncm codes in Conta Azul.
- `list_opening_balances` — List opening balances in Conta Azul.
- `list_payables` — List payables using at least one complete due, creation, or modification date range. Each range must be ordered and span at most 365 days.
- `list_people` — List customers, suppliers, and carriers with filters and pagination.
- `list_product_categories` — List product categories in Conta Azul.
- `list_products` — List products in Conta Azul.
- `list_quotes` — List quotes in Conta Azul.
- `list_receivables` — List receivables using at least one complete due, creation, or modification date range. Each range must be ordered and span at most 365 days.
- `list_sale_items` — List sale items in Conta Azul.
- `list_sales` — List sales in Conta Azul.
- `list_salespeople` — List salespeople in Conta Azul.
- `list_service_invoices` — List service invoices in Conta Azul.
- `list_services` — List services by name, code, or description.
- `list_settlements` — List settlements in Conta Azul.
- `list_transfers` — List transfers in Conta Azul.
- `list_units` — List units in Conta Azul.
- `reject_capture` — Reject a capture and hide its suggested financial event from processing history. [destructive]
- `replace_person` — Replace a person's complete registration details. [destructive]
- `submit_document_capture` — Download a PDF, JPEG, PNG, or BMP from a public URL and submit it for document extraction. The maximum size is 10 MB. Review extracted data before accepting a financial event. [write]
- `terminate_contract` — Terminate contract in Conta Azul. [destructive]
- `update_cost_center` — Update cost center in Conta Azul. [destructive]
- `update_installment` — Update installment in Conta Azul. [destructive]
- `update_person` — Update selected person fields, including active status. [destructive]
- `update_product` — Update product in Conta Azul. [write]
- `update_sale` — Update sale in Conta Azul. [destructive]
- `update_service` — Update selected service details. [write]
- `update_settlement` — Update settlement in Conta Azul. [write]

## Safety

- Untagged actions are reads (get / list / search) — safe to run directly.
- **Actions tagged `[write]` change Conta Azul state — confirm the exact payload and effect with the user before running.**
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

- **`scope_missing` / `credential_expired` / `app_not_ready` / `app_not_found`** — Conta Azul is not connected, or the connection expired or lacks a scope. Connect once (auth type: OAuth2) at:

  ```text
  https://console.oomol.com/connections/conta_azul
  ```

- **`OOMOL_INSUFFICIENT_CREDIT`** — OOMOL billing stop. Recharge at `https://console.oomol.com/billing/token-recharge` before retrying.

- **HTTP 402 without `OOMOL_INSUFFICIENT_CREDIT`** — the third-party account itself has no active plan or credit. Report the provider error message as is; do not ask the user to recharge OOMOL.

## Resources

- Conta Azul homepage: https://contaazul.com
- API documentation: https://developers.contaazul.com/introduction
