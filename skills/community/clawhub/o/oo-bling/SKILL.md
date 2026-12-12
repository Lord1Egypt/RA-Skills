---
name: oo-bling
description: "Bling (bling.com.br). Use this skill for ANY Bling request — reading, creating, updating, and deleting data. Whenever a task involves Bling, use this skill instead of calling the API directly."
allowed-tools: [Bash(oo *)]
metadata:
  title: "Bling"
  author: "OOMOL"
  version: "1.0.0"
  services: ["bling"]
  icon: "https://static.oomol.com/logo/third-party/bling.svg"
---

# Bling

Operate **Bling** through your OOMOL-connected account. This skill calls the `bling` connector with the [oo CLI](https://github.com/oomol-lab/oo-cli); OOMOL injects credentials server-side, so you never handle raw tokens.

## Running an action

Assume the user has already installed the oo CLI, signed in, and connected Bling. **Do not run `oo auth login` or open the connection URL proactively — just run the action.** Fall back to [First-time setup](#first-time-setup) only when a command actually fails with an auth or connection error.

**1. Inspect the contract** to get the authoritative input/output schema before building a payload:

```bash
oo connector schema "bling" --action "<action_name>"
```

**2. Run the action** with a JSON payload that matches the input schema:

```bash
oo connector run "bling" --action "<action_name>" --data '<json>' --json
```

- `--data` takes a JSON object string or `@path/to/file.json`; omit it to send `{}`.
- The response is `{ "data": ..., "meta": { "executionId": "..." } }`; the execution id lives under `meta.executionId`.

Each action is listed below with a one-line description; actions that change state carry a `[write]` or `[destructive]` tag. Before constructing `--data`, fetch the action's live schema with `oo connector schema` to get its authoritative input fields.

## Available actions

- `add_product_components` — Add components to a product composition. [write]
- `calculate_operation_taxes` — Calculate taxes for a product under an existing fiscal operation nature using caller-supplied destination and tax regime.
- `cancel_boletos` — Cancel boletos for an origin or individual account using the required Bling authorization code. [destructive]
- `cancel_service_invoice` — Cancel a service invoice with a reason and justification. [destructive]
- `create_batch_movement` — Record a batch receipt, issue, or balance adjustment. The batch ID is supplied once in the action input. [write]
- `create_cash_entry` — Create a cash or bank ledger entry. [write]
- `create_consumer_invoice` — Create an NFC-e invoice draft. Use send_consumer_invoice to submit it for issuance. [write]
- `create_contact` — Create a customer, supplier, or other contact in Bling. [write]
- `create_contract` — Create a recurring contract with billing and invoice settings. [write]
- `create_custom_field` — Create a custom field for a module. [write]
- `create_financial_category` — Create an income or expense category. [write]
- `create_invoice` — Create an NF-e invoice draft. Use send_invoice to submit it for issuance. [write]
- `create_logistics` — Create a custom logistics provider with shipping services. [write]
- `create_marketplace_listing` — Create a marketplace listing with attributes, images, and optional variations. [write]
- `create_payable` — Create a payable, optionally with recurrence. [write]
- `create_payment_method` — Create a payment method. [write]
- `create_product` — Create a product, service, composition, or product with variations in Bling. [write]
- `create_product_category` — Create a product category, optionally under a parent. [write]
- `create_product_group` — Create a product group, optionally under a parent. [write]
- `create_product_supplier` — Link a supplier to a product with purchase prices. [write]
- `create_production_order` — Create a production order. [write]
- `create_purchase_order` — Create a purchase order for a supplier. [write]
- `create_quote` — Create a commercial proposal. [write]
- `create_receivable` — Create a receivable, optionally with installments or recurrence. [write]
- `create_sales_order` — Create a sales order with its customer, items, and payment terms. [write]
- `create_service_invoice` — Create an NFS-e service invoice draft with services, installments, and caller-supplied tax settings. [write]
- `create_service_order` — Create a service order. [write]
- `create_shipment` — Create a shipment from existing shipping parcels. [write]
- `create_shipping_parcel` — Create a shipping parcel linked to a sale or invoice and a shipping service. [write]
- `create_shipping_services` — Create shipping services for a logistics provider. [write]
- `create_status` — Create a business status for a module. [write]
- `create_status_transition` — Create a status transition and its associated actions. [write]
- `create_stock_movement` — Record a stock receipt, issue, or inventory balance adjustment for a product and warehouse. [write]
- `create_store_category` — Create a store category link. [write]
- `create_store_product` — Create a product-to-store listing link. [write]
- `create_warehouse` — Create a warehouse in Bling. [write]
- `delete_cash_entry` — Delete a cash or bank ledger entry. [destructive]
- `delete_contact` — Delete a contact from Bling. [destructive]
- `delete_contacts` — Delete multiple contacts from Bling. [destructive]
- `delete_contract` — Delete a recurring contract. [destructive]
- `delete_custom_field` — Delete a custom field. [destructive]
- `delete_financial_categories` — Delete multiple income and expense categories. [destructive]
- `delete_financial_category` — Delete an income or expense category. [destructive]
- `delete_invoices` — Delete selected NF-e invoices. The result includes deleted IDs and any upstream warnings. [destructive]
- `delete_logistics` — Delete a logistics provider. [destructive]
- `delete_marketplace_listing` — Delete a marketplace listing. [destructive]
- `delete_payable` — Delete a payable. [destructive]
- `delete_payment_batch` — Delete a payment batch (bordero). [destructive]
- `delete_payment_method` — Delete a payment method. [destructive]
- `delete_product` — Delete a product from Bling. [destructive]
- `delete_product_batches` — Delete product batches. [destructive]
- `delete_product_category` — Delete a product category. [destructive]
- `delete_product_group` — Delete a product group. [destructive]
- `delete_product_groups` — Delete multiple product groups. [destructive]
- `delete_product_structures` — Remove the compositions of selected products. [destructive]
- `delete_product_supplier` — Delete a product supplier link. [destructive]
- `delete_production_order` — Delete a production order. [destructive]
- `delete_products` — Delete multiple products from Bling. [destructive]
- `delete_purchase_order` — Delete a purchase order. [destructive]
- `delete_quote` — Delete a commercial proposal. [destructive]
- `delete_quotes` — Delete multiple commercial proposals. [destructive]
- `delete_receivable` — Delete a receivable. [destructive]
- `delete_sales_order` — Delete a sales order. [destructive]
- `delete_sales_orders` — Delete multiple sales orders. [destructive]
- `delete_service_invoice` — Delete a service invoice. [destructive]
- `delete_service_order` — Delete a service order. [destructive]
- `delete_shipment` — Delete a shipment. [destructive]
- `delete_shipping_parcel` — Delete a shipping parcel. [destructive]
- `delete_status` — Delete a business status definition. [destructive]
- `delete_status_transition` — Delete a status transition. [destructive]
- `delete_store_category` — Delete a store category link. [destructive]
- `delete_store_product` — Delete a product-to-store listing link. [destructive]
- `disable_batch_tracking` — Disable batch tracking for a product. [destructive]
- `download_invoice` — Download NF-e PDF or XML documents to temporary URLs. Connector decodes and decompresses Bling's document response.
- `generate_production_orders` — Generate production orders on demand from Bling's outstanding production needs. [write]
- `generate_sales_order_consumer_invoice` — Generate an NFC-e from a sales order and return its invoice ID. [write]
- `generate_sales_order_invoice` — Generate an NF-e from a sales order and return its invoice ID. Sending the invoice is a separate action. [write]
- `generate_variation_combinations` — Calculate variation combinations from attribute options for a parent product.
- `get_accounting_account` — Get an accounting account.
- `get_batch_movement` — Get a batch movement.
- `get_batch_stock` — Get a product batch's balance in a warehouse.
- `get_batch_tracking` — Check which products use batch tracking.
- `get_batches_stock` — Get balances for selected product batches in a warehouse.
- `get_cash_entry` — Get a cash or bank ledger entry.
- `get_company` — Get the connected company's basic identity and account information.
- `get_consumer_invoice` — Get an NFC-e invoice, including items, status, and available document links.
- `get_contact` — Get a Bling contact and its addresses, financial settings, and contact people.
- `get_contact_types` — Get the types assigned to a contact.
- `get_contract` — Get a recurring contract and billing settings.
- `get_custom_field` — Get a custom field definition.
- `get_final_consumer` — Get the default final-consumer contact in Bling.
- `get_financial_category` — Get an income or expense category.
- `get_invoice` — Get an NF-e invoice, including items, status, and available document links.
- `get_listing_category_attributes` — Get the required and optional attributes for a marketplace category.
- `get_logistics` — Get a logistics provider and its shipping services.
- `get_marketplace_listing` — Get a marketplace listing and its attributes.
- `get_notification_count` — Get the notification count, optionally by month.
- `get_payable` — Get a payable.
- `get_payment_batch` — Get a payment batch (bordero).
- `get_payment_method` — Get payment method settings.
- `get_price_list` — Get a price list.
- `get_product` — Get a product including its variations, stock, tax, and media details.
- `get_product_batch` — Get a product batch.
- `get_product_batch_total` — Get the combined balance of a product's batches across warehouses.
- `get_product_category` — Get a product category.
- `get_product_group` — Get a product group.
- `get_product_price_lists` — Get price lists for up to 100 products. Supply categoria and idVinculo together to filter by a linked entity.
- `get_product_structure` — Get the components and stock rules of a composed product.
- `get_product_supplier` — Get a product supplier link and purchase prices.
- `get_product_variations` — Get the variations of a parent product.
- `get_production_order` — Get a production order and its products.
- `get_purchase_order` — Get a purchase order.
- `get_quote` — Get a commercial proposal.
- `get_receivable` — Get a receivable.
- `get_sales_channel` — Get a sales channel and its store settings.
- `get_sales_order` — Get a sales order with items, installments, and shipping details.
- `get_salesperson` — Get a salesperson.
- `get_service_invoice` — Get an NFS-e service invoice and its fiscal status.
- `get_service_invoice_settings` — Get NFS-e issuance, numbering, tax, and email settings. Municipal portal credentials are omitted from the returned settings.
- `get_service_order` — Get a service order with equipment, parts, services, and installments.
- `get_shipment` — Get a shipment and its parcels.
- `get_shipping_labels` — Get PDF or ZPL label links for a sales order. Bling currently accepts one sale per request.
- `get_shipping_parcel` — Get a shipping parcel and its tracking information.
- `get_shipping_service` — Get a shipping service.
- `get_status` — Get a business status definition.
- `get_status_transition` — Get a status transition.
- `get_stock_balances` — Get physical and virtual stock balances for products across warehouses. Multi-company balances accept at most 100 products per request.
- `get_store_category` — Get a store category link.
- `get_store_product` — Get a store product listing.
- `get_warehouse` — Get warehouse settings.
- `get_warehouse_batch_total` — Get the combined balance of a product's batches in a warehouse.
- `get_warehouse_stock_balances` — Get stock balances for products in one warehouse.
- `list_accounting_accounts` — List accounting accounts and bank carriers used by financial operations.
- `list_batch_movements` — List movements recorded for a batch.
- `list_boletos` — List boletos generated from a sale or invoice.
- `list_cash_entries` — Search cash and bank ledger entries.
- `list_consumer_invoices` — Search NFC-e invoices by dates, access key, number, carrier, or status.
- `list_contact_types` — List available contact types to select customer or supplier classifications.
- `list_contacts` — Search customers, suppliers, and other contacts in Bling, one page at a time.
- `list_contracts` — Search recurring contracts by creation, billing dates, contact, or status.
- `list_custom_field_modules` — List modules supporting custom fields.
- `list_custom_field_types` — List supported custom field types.
- `list_custom_fields` — List a module's custom fields.
- `list_financial_categories` — List income and expense categories.
- `list_invoices` — Search NF-e invoices by dates, access key, number, carrier, or status.
- `list_listing_categories` — Discover marketplace categories before creating a listing.
- `list_logistics` — List shipping integrations and logistics providers.
- `list_marketplace_listings` — List marketplace listings by integration, store, product, or status.
- `list_module_statuses` — Get available statuses for a business module before changing an order's status.
- `list_notifications` — List Bling notifications, optionally by month.
- `list_operation_natures` — List fiscal operation natures before creating invoices or calculating taxes.
- `list_payables` — Search payables by issue, due, payment dates, supplier, or status.
- `list_payment_methods` — List payment methods for orders, installments, and accounts.
- `list_price_list_products` — List the products and prices in a price list.
- `list_price_lists` — List price lists by type, category, and validity dates.
- `list_product_batches` — List product batches by products, warehouses, expiry, manufacture, or creation dates.
- `list_product_categories` — List product categories.
- `list_product_groups` — Search product groups by group or parent name.
- `list_product_suppliers` — List product-to-supplier links.
- `list_production_orders` — List production orders by status.
- `list_products` — Search Bling products by SKU, name, GTIN, category, dates, or stock balance.
- `list_purchase_orders` — Search purchase orders by supplier, status, dates, or linked invoices.
- `list_quotes` — Search commercial proposals by contact, date range, or status.
- `list_receivables` — Search receivables by due, issue, or receipt dates, customer, category, and status.
- `list_sales_channel_types` — List integration types available for sales channels.
- `list_sales_channels` — List sales channels and stores.
- `list_sales_orders` — Search sales orders by customer, dates, store, status, or order number.
- `list_salespeople` — Search salespeople and their related contacts or stores.
- `list_service_invoices` — Search NFS-e service invoices by issue date or status.
- `list_service_orders` — Search service orders by customer, equipment serial number, dates, salesperson, or status.
- `list_shipments` — List shipments for a logistics provider and status.
- `list_shipping_services` — List shipping services.
- `list_status_actions` — List actions available for status transitions in a module.
- `list_status_modules` — Discover business modules with configurable statuses.
- `list_status_transitions` — List status transitions for a business module.
- `list_store_categories` — List links between store categories and product categories.
- `list_store_products` — List product listings linked to stores.
- `list_warehouses` — List warehouses and identify IDs for stock queries or movements.
- `mark_notification_read` — Mark a notification as read. [write]
- `pause_marketplace_listing` — Pause a marketplace listing. [destructive]
- `post_consumer_invoice_accounts` — Create financial postings for an NFC-e invoice. [write]
- `post_consumer_invoice_stock` — Post an NFC-e invoice to stock using the configured warehouse. [write]
- `post_consumer_invoice_warehouse_stock` — Post an NFC-e invoice to stock in a selected warehouse. [write]
- `post_invoice_accounts` — Create financial postings for an NF-e invoice. [write]
- `post_invoice_stock` — Post an NF-e invoice to stock using the configured warehouse. [write]
- `post_invoice_warehouse_stock` — Post an NF-e invoice to stock in a selected warehouse. [write]
- `post_purchase_order_accounts` — Create financial postings for a purchase order. [write]
- `post_purchase_order_stock` — Post a purchase order to stock. [write]
- `post_sales_order_accounts` — Create financial postings for a sales order. [write]
- `post_sales_order_stock` — Post a sales order to stock using Bling's configured warehouse. [write]
- `post_sales_order_warehouse_stock` — Post a sales order to stock in a selected warehouse. [write]
- `publish_marketplace_listing` — Publish a marketplace listing. [write]
- `remove_product_components` — Remove selected components from a product composition. [write]
- `rename_variation_attribute` — Rename an attribute across the variations of a parent product. [write]
- `replace_contact` — Save complete contact details in Bling. Status E deletes and I deactivates the contact. [destructive]
- `replace_product` — Save complete product details. Can deactivate products or clear stock during conversion to variations. [destructive]
- `replace_product_supplier` — Save a complete product supplier link. [write]
- `replace_sales_order` — Save complete sales order details. Use set_sales_order_status to change its status. [write]
- `reverse_consumer_invoice_accounts` — Reverse financial postings for an NFC-e invoice. [destructive]
- `reverse_consumer_invoice_stock` — Reverse stock postings for an NFC-e invoice. [destructive]
- `reverse_invoice_accounts` — Reverse financial postings for an NF-e invoice. [destructive]
- `reverse_invoice_stock` — Reverse stock postings for an NF-e invoice. [destructive]
- `reverse_purchase_order_accounts` — Reverse a purchase order's financial postings. [destructive]
- `reverse_purchase_order_stock` — Reverse a purchase order's stock postings. [destructive]
- `reverse_sales_order_accounts` — Reverse a sales order's financial postings. [destructive]
- `reverse_sales_order_stock` — Reverse a sales order's stock postings. [destructive]
- `save_product_batches` — Save product batches and their warehouse links. Use set_batch_status to activate or deactivate a batch. [write]
- `send_consumer_invoice` — Submit an NFC-e invoice for issuance. Use get_consumer_invoice to inspect the resulting fiscal status. [write]
- `send_invoice` — Submit an NF-e invoice for issuance. Use get_invoice to inspect the resulting fiscal status. [write]
- `send_service_invoice` — Submit a service invoice for issuance. Inspect get_service_invoice for its fiscal status. [write]
- `set_batch_status` — Activate or deactivate a batch. [destructive]
- `set_contact_status` — Activate, deactivate, or delete a contact by setting its status. [destructive]
- `set_contacts_status` — Set the status of multiple contacts, including deactivation or deletion. [destructive]
- `set_custom_field_status` — Activate or deactivate a custom field. [destructive]
- `set_default_payment_method` — Set the default payment method for payments, returns, or credit sales. [write]
- `set_payment_method_status` — Activate or deactivate a payment method. [destructive]
- `set_product_status` — Activate, deactivate, or delete a product by setting its status. [destructive]
- `set_product_structure` — Save a product composition and its stock rules. [write]
- `set_production_order_status` — Change a production order's status, optionally recording quantities and losses on completion. [destructive]
- `set_products_status` — Set the status of multiple products, including deactivation or deletion. [destructive]
- `set_purchase_order_status` — Change a purchase order's status, including cancellation. [destructive]
- `set_quote_status` — Change a proposal's status, including rejection or completion. [destructive]
- `set_sales_order_status` — Change a sales order's status, including cancellation. Discover status IDs with the status-module actions. [destructive]
- `set_service_order_status` — Change a service order's status, including rejection or completion. [destructive]
- `set_shipping_service_status` — Activate or deactivate a shipping service. [destructive]
- `settle_payable` — Record payment of a payable. [write]
- `settle_receivable` — Record receipt of a receivable with optional interest, fees, or discount. [write]
- `update_batch_movement_notes` — Update the notes of a batch movement. [write]
- `update_cash_entry` — Update a cash or bank ledger entry. [write]
- `update_consumer_invoice` — Save an NFC-e invoice draft. [write]
- `update_contact` — Update only supplied contact fields. Nested omitted fields stay unchanged; empty tiposContato or pessoasContato clears that collection. Status E deletes and I deactivates. [destructive]
- `update_contract` — Save a contract, including deactivation or settlement through its status. [destructive]
- `update_custom_field` — Update custom field settings, including activation or deactivation. [destructive]
- `update_financial_category` — Update an income or expense category. [write]
- `update_invoice` — Save an NF-e invoice draft. [write]
- `update_logistics` — Update or disable a logistics provider. [destructive]
- `update_marketplace_listing` — Update marketplace listing content and prices. [write]
- `update_payable` — Save a payable’s due date, amount, contact, and financial details. [write]
- `update_payment_method` — Save payment method settings, including activation or deactivation. [destructive]
- `update_product` — Update supplied product fields and preserve omitted fields. Can deactivate products or clear stock during conversion to variations. [destructive]
- `update_product_batch` — Update a batch's code, dates, or sale window. [write]
- `update_product_category` — Rename a product category. [write]
- `update_product_component` — Update a component and its quantity in a product composition. [write]
- `update_product_group` — Update a product group. [write]
- `update_product_supplier` — Update supplied supplier pricing or warranty fields without changing the linked product or supplier. [write]
- `update_production_order` — Save a production order, including its status. [destructive]
- `update_purchase_order` — Save a purchase order, including status changes that may cancel it. [destructive]
- `update_quote` — Save a commercial proposal, including its status. [destructive]
- `update_receivable` — Save a receivable’s due date, amount, contact, and financial details. [write]
- `update_sales_order` — Update supplied sales order fields and preserve omitted fields. Use set_sales_order_status to change its status. [write]
- `update_service_invoice_settings` — Update NFS-e issuance, numbering, tax, email, and municipal portal settings. [write]
- `update_service_order` — Update service order details. [write]
- `update_shipment` — Save shipment details, including cancellation through its status. [destructive]
- `update_shipping_parcel` — Update shipping parcel dimensions, delivery options, and tracking information. [write]
- `update_shipping_service` — Update or deactivate a shipping service. [destructive]
- `update_status` — Update a business status definition. [write]
- `update_status_transition` — Update or deactivate a status transition. [destructive]
- `update_stock_movement` — Update a stock movement's price, cost, or notes. [write]
- `update_store_category` — Update a store category link. [write]
- `update_store_product` — Update a store product listing and its prices. [write]
- `update_warehouse` — Update warehouse settings, including activation or deactivation. [destructive]

## Safety

- Untagged actions are reads (get / list / search) — safe to run directly.
- **Actions tagged `[write]` change Bling state — confirm the exact payload and effect with the user before running.**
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

- **`scope_missing` / `credential_expired` / `app_not_ready` / `app_not_found`** — Bling is not connected, or the connection expired or lacks a scope. Connect once (auth type: OAuth2) at:

  ```text
  https://console.oomol.com/connections/bling
  ```

- **`OOMOL_INSUFFICIENT_CREDIT`** — OOMOL billing stop. Recharge at `https://console.oomol.com/billing/token-recharge` before retrying.

- **HTTP 402 without `OOMOL_INSUFFICIENT_CREDIT`** — the third-party account itself has no active plan or credit. Report the provider error message as is; do not ask the user to recharge OOMOL.

## Resources

- Bling homepage: https://www.bling.com.br
- API documentation: https://developer.bling.com.br/bling-api
