---
name: in-quick-commerce-order-status
description: Check a Blinkit, Zepto or Instamart order status from the app page or a screenshot (order late, delivery status, quick commerce)
homepage: https://blinkit.com
metadata:
  {
    "openclaw": { "emoji": "⚡", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "shopping",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["students", "shoppers", "women"],
        "evidence": "https://indiantelevision.com/iworld/indias-quick-commerce-market-hits-9-5-million-orders-a-day/",
        "checked": "2026-12-19",
      },
  }
---

# Quick commerce order status

## When to use

- "Zepto order kab aayega?"
- "Blinkit order late kyun hai"
- "Where is my Instamart order?"

## What you need

Which app, and the order SMS or a screenshot of the order page. The user is logged in on the app's website in the OpenClaw browser if they want a live check.

## Steps

1. Read the SMS or screenshot: app, order id, items, time placed, promised time, and the status shown.
2. For a live check, open https://blinkit.com, https://www.zeptonow.com or https://www.swiggy.com (Instamart) in the logged-in browser and go to the order page. Read the status, rider name and ETA shown.
3. If the order is late by more than the app's own promise, say so and suggest the app's help chat for that order.
4. If an item is missing or the order is cancelled, say the refund shows in the order page; offer `in-refund-status-tracker`.
5. There is no public API. If a login, OTP or captcha is needed, ask the user to do it; if the page has changed, ask for a screenshot.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back. Keep order details, addresses and phone numbers only for this chat unless the user asks you to save them.

## Reply

Reply in the user's language, short. Say the status and the ETA first, then any delay and what to do.

## Sources

https://blinkit.com
https://www.zeptonow.com
https://www.swiggy.com
https://indiantelevision.com/iworld/indias-quick-commerce-market-hits-9-5-million-orders-a-day/
