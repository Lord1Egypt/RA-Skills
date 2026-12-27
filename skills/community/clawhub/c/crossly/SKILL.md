---
name: crossly
description: Every Crossly skill in one. Crosslist to eBay, Poshmark, Mercari and more, and run inventory, orders, offers, messages, shipping, reports and automation via MCP, CLI or API.
---

# Crossly (all skills)

Crossly (https://crossly.net) lists one inventory on many marketplaces and runs the store behind it: orders, offers,
messages, shipping, money and automation. This skill holds every Crossly guide. Pick the one that matches the task
from the index below, read that file, and follow it. Read only what the task needs; each guide stands alone.

If the Crossly tools are not available yet (no `crossly` MCP server, or calls return 401), start with
[setup](references/crossly-setup.md).

## Get started

- [setup](references/crossly-setup.md): Connect an AI agent to a Crossly store and get its marketplaces ready to sell.
- [mcp-server](references/crossly-mcp-server.md): Connect an AI agent to a Crossly seller account through the official MCP server @crossly/mcp (npx -y @crossly/mcp, env CROSSLY_PAT), choose least-privilege PAT scopes, and drive the store with its tools (get_me, list_listings, crosspost_listing, update_listing, delist, list_orders, submit_tracking, list_sales, register_webhook, validate_automation_recipe, import_automation_recipes…).
- [cli](references/crossly-cli.md): Drive Crossly from the terminal and from scripts or agents with @crossly/cli (bin crossly, 0.3.0).
- [api-setup](references/crossly-api-setup.md): Set up a Crossly (crossly.net) API integration.
- [api-conventions](references/crossly-api-conventions.md): The rules every Crossly /v1 call follows.
- [sandbox-testing](references/crossly-sandbox-testing.md): Test a Crossly integration without touching real stores, marketplaces or money.
- [marketplace-connections](references/crossly-marketplace-connections.md): Connect and monitor a seller's marketplace accounts through the Crossly API.
- [team-stores](references/crossly-team-stores.md): Work with Crossly's multiple stores per account and per-store team permissions.

## Listings and crossposting

- [crosspost-listing](references/crossly-crosspost-listing.md): Crosspost a Crossly listing or inventory item to more marketplaces (eBay, Poshmark, Mercari, Depop, Etsy, Grailed, Vinted, Whatnot, Shopify and more) through the Crossly MCP tools.
- [crosspost](references/crossly-crosspost.md): Crosspost a listing to several marketplaces (Poshmark, eBay, Mercari, Depop, Etsy, Grailed, Vinted, Whatnot, Shopify and more) through the Crossly API.
- [listing-overrides](references/crossly-listing-overrides.md): Tailor a Crossly listing per marketplace.
- [bulk-operations](references/crossly-bulk-operations.md): Run Crossly actions on many listings or inventory items in one call.
- [ai-listing-tools](references/crossly-ai-listing-tools.md): Use Crossly's AI helpers on the seller's own AI provider key.
- [catalog-lookup](references/crossly-catalog-lookup.md): Identify an item and describe it the way every marketplace wants.

## Inventory and imports

- [inventory](references/crossly-inventory.md): Manage Crossly inventory items, the physical stock behind every listing.
- [stock-fix](references/crossly-stock-fix.md): Find and fix inventory and stock problems in a Crossly store with the Crossly MCP tools.
- [imports-sync](references/crossly-imports-sync.md): Bring existing stock into Crossly and keep it in step.

## Selling: orders, offers, messages

- [orders-sales](references/crossly-orders-sales.md): Read and act on Crossly orders and sales across every marketplace.
- [handle-offers](references/crossly-handle-offers.md): Review open buyer offers across a Crossly store and accept, counter or decline each one with the seller's approval.
- [pricing-offers](references/crossly-pricing-offers.md): Price and negotiate on Crossly through the API.
- [inbox-messages](references/crossly-inbox-messages.md): Read and answer buyer messages from every marketplace through Crossly's unified inbox.
- [shipping-labels](references/crossly-shipping-labels.md): Ship Crossly orders through the API.
- [returns-refunds](references/crossly-returns-refunds.md): Refund, cancel, return and dispute Crossly orders through the API.
- [customers-integrations](references/crossly-customers-integrations.md): Read Crossly's aggregated customers (buyers grouped by handle across every marketplace) and connect them to outside tools.

## Money and reports

- [daily-sales-report](references/crossly-daily-sales-report.md): Produce a short daily (or weekly or monthly) sales report for a Crossly store using the Crossly MCP tools.
- [analytics-profit](references/crossly-analytics-profit.md): Report a Crossly seller's sales, net profit and taxes through the API.
- [payouts-billing](references/crossly-payouts-billing.md): Read and act on a Crossly seller's money through the API, safely.
- [ads](references/crossly-ads.md): Run Crossly ads through the API.

## Automation

- [workflows](references/crossly-workflows.md): Build, validate, import, activate and run Crossly workflows, the one automation engine (a graph of trigger, action, lookup and flow nodes).
- [automation-recipes](references/crossly-automation-recipes.md): Write, validate and import a Crossly automation recipe, the portable JSON format for one automation rule (schemaVersion 1, trigger, optional condition, action) described by https://crossly.net/schemas/automation-recipe-v1.json.
- [webhooks](references/crossly-webhooks.md): Receive and verify Crossly webhooks correctly.
- [activity-log](references/crossly-activity-log.md): Find out what Crossly did and why.

## Storefront, wholesale and buyers

- [storefront-shop](references/crossly-storefront-shop.md): Manage a seller's own Crossly storefront over the API.
- [embed-storefront](references/crossly-embed-storefront.md): Put a seller's Crossly listings on any website with @crossly/embed custom elements (crossly-catalog, crossly-buy-button, crossly-index, crossly-mark) and a crossly_pk_ publishable key.
- [wholesale](references/crossly-wholesale.md): Run a seller's Crossly wholesale (B2B) store over the API.
- [buyer-api](references/crossly-buyer-api.md): Build a shopper's app on the Crossly Buyer API (/v1/buyer/*) with a buyer OAuth token (buyer:* scopes, no PAT) and @crossly/buyer-sdk createBuyerClient.
- [buyer-shopping-agent](references/crossly-buyer-shopping-agent.md): Build an AI shopping agent on the Crossly Buyer API.
- [oauth-apps](references/crossly-oauth-apps.md): Build a third-party app on Crossly.
