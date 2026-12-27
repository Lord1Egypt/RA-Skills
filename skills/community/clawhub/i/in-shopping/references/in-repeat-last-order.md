---
name: in-repeat-last-order
description: Reorder your last or usual order from a shopping app's order history and stop before paying (repeat order, wahi order, monthly milk)
homepage: https://indiantelevision.com/iworld/indias-quick-commerce-market-hits-9-5-million-orders-a-day/
metadata:
  {
    "openclaw": { "emoji": "🔁", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "shopping",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "salaried", "women"],
        "evidence": "https://indiantelevision.com/iworld/indias-quick-commerce-market-hits-9-5-million-orders-a-day/",
        "checked": "2026-12-19",
      },
  }
---

# Reorder usual items

## When to use

- "Wahi pichla order dubara karo"
- "Monthly milk subscription lagao"
- "Reorder my last grocery order"

## What you need

Which app and site, which order (last, or one from a date), and any items to change. The user is logged in to the site in the OpenClaw browser.

## Steps

1. Open the app's website the user names in the logged-in browser and go to the order history. Pick the order the user means.
2. Read the items, sizes, quantities and the old prices. Use the site's reorder option if it has one; otherwise add items one by one.
3. Check the new prices, stock, delivery address, slot and fees. Tell the user what changed since the last order.
4. For a subscription, show the plan, frequency, start date and price before anything is set.
5. Stop at the cart. Show it and wait for approval before placing the order or the subscription. The user pays themselves.
6. If a site shows a captcha or OTP, ask the user. If the order history is missing or the layout changed, ask for a screenshot.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back. Keep order details, addresses and phone numbers only for this chat unless the user asks you to save them.

## Reply

Reply in the user's language, short. Say the cart total and what changed first, then ask for approval.

## Sources

https://indiantelevision.com/iworld/indias-quick-commerce-market-hits-9-5-million-orders-a-day/
