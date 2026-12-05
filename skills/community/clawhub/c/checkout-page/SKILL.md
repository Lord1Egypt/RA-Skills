---
name: checkout-page
description: Build and run checkout pages, events and forms on Checkout Page through its MCP server, and look up payments, bookings, subscriptions and customers. Use when the user wants to sell something online, set up event tickets or registrations, create a coupon, add a checkout to a website, or check sales in their Checkout Page account.
---

# Checkout Page

Checkout Page is a checkout platform on Stripe Connect. Sellers build checkout pages, events and forms. Payments go straight to the seller's own Stripe account.

This skill uses the Checkout Page MCP server at `https://mcp.checkoutpage.com` (Streamable HTTP, OAuth). Full tool list: https://checkoutpage.com/docs/build/mcp

## Connect

If the Checkout Page tools are not available, add the MCP server first:

```json
{
  "mcpServers": {
    "checkout-page": {
      "type": "http",
      "url": "https://mcp.checkoutpage.com"
    }
  }
}
```

The first call opens a browser sign-in. The user signs in to Checkout Page and picks one store. There are no API keys. A new account is free at https://checkoutpage.com.

## Pick the right thing to build

- **Checkout page**: one or more products or prices with a pay button. Use `create_checkout_page`.
- **Event**: a date, ticket types and a capacity. Use `create_event`, then `create_ticket_type` for each ticket.
- **Form**: collects answers, with or without a payment. Use `create_form`, then `create_field` for each question.

Read before you write. Use the `list_*` and `get_*` tools to find the right page, event or form before you change it.

## Common tasks

- Sell a product: `create_product`, then `create_checkout_page` with it.
- Event with tickets: `create_event`, then `create_ticket_type` for each tier (for example Early bird and Standard).
- Discount: `create_coupon` with the percent or amount and an end date.
- Add a page to a website: `add_to_website` returns code for an embed, a popup button or a link.
- Style a page: `list_theme_properties`, then `create_theme` or `update_theme`.
- Sales report: `list_payments` for a date range, `list_customers` for top customers.
- Attendees: `list_bookings` and `list_tickets` for an event.
- Form answers: `list_submissions` for a form.

## Be careful with these

- Changes to a live page change what customers see and pay. The server asks the user to confirm these changes. Wait for the answer. Do not try to work around it.
- `delete_*` tools cannot be undone. Say what will be deleted and ask first.
- `create_invoice` emails the customer an invoice as soon as it runs.
- `create_booking` issues real tickets and sends the confirmation email.
- `prepare_subscription_cancellation` does not cancel. It returns the dashboard link where the user cancels.
- Prices are in the store's currency. Ask if the currency is not clear.

## Help

Docs: https://checkoutpage.com/docs/build/mcp. Support: support@checkoutpage.com.
