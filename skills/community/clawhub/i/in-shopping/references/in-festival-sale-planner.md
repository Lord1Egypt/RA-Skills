---
name: in-festival-sale-planner
description: Plan a festive sale purchase with a watchlist and target price (Big Billion Days, Great Indian Festival, Diwali sale, price drop alert)
homepage: https://buyhatke.com
metadata:
  {
    "openclaw": { "emoji": "🛒", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "shopping",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["salaried", "students"],
        "evidence": "https://www.ibef.org/industry/ecommerce",
        "checked": "2026-12-19",
      },
  }
---

# Plan for Big Billion/Great Indian sale

## When to use

- "Diwali sale me TV lena hai, kya karun?"
- "Set a price drop alert for this phone"
- "Sale se pehle watchlist bana do"

## What you need

The product names or links, the budget, and the target price for each. The user must be logged in to the shopping site in the OpenClaw browser. Ask which platforms to watch.

## Steps

1. Ask for up to 10 products, a model or link for each, the maximum price the user will pay, and the last date they can wait.
2. Open each product page in the logged-in browser on the platform the user names. Read the current price, seller, and any bank-offer text shown on the page.
3. Write a watchlist table: product, link, current price, target price, date checked. Keep it in the chat; save it only if the user says yes.
4. If the user wants alerts, suggest a price tracker from the pages the user already uses, such as https://buyhatke.com, and tell them to set the alert there. Do not claim you will watch prices in the background unless the user sets a reminder.
5. When the user asks again, reopen each link and compare with the target. Mark items at or below target as "buy now".
6. If a page shows a captcha, an OTP prompt or a changed layout, stop, tell the user, and ask them to complete it or paste the price.
7. Before the sale, remind the user that sale prices often change by the hour, and that a discount is only real against the earlier price; offer `in-price-history-check`.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back. Keep order details, addresses and phone numbers only for this chat unless the user asks you to save them.

## Reply

Reply in the user's language, short. Say which items are at or below target first, then the rest with the gap to target. Offer to recheck on a date the user picks.

## Sources

https://www.ibef.org/industry/ecommerce
https://buyhatke.com
