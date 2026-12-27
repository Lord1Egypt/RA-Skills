---
name: in-grocery-list-builder
description: Turn a grocery list into a ready cart on BigBasket, Blinkit or JioMart and stop before paying (rashan list, sabzi, atta, dal, cart)
homepage: https://www.bigbasket.com
metadata:
  {
    "openclaw": { "emoji": "🧺", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "shopping",
        "access": "browser_login",
        "languages": ["hi", "en", "ta", "bn", "te", "mr"],
        "users": ["elders", "families", "women"],
        "evidence": "https://www.ibef.org/news/quick-commerce-orders-soar-to-rs-64-000-crore-us-7-47-billion-in-fy25-to-touch-rs-2-00-000-crore-us-23-34-billion-by-fy28",
        "checked": "2026-12-19",
      },
  }
---

# Grocery list to cart

## When to use

- "Is mahine ka rashan list banao"
- "Dal chawal aata sabzi order karo"
- "Add milk, bread and eggs to my BigBasket cart"

## What you need

The list (typed, spoken text, or a photo of a handwritten list), the app to use, quantities, brand preferences, and the delivery address already saved in the user's account. The user is logged in in the OpenClaw browser.

## Steps

1. Read the list and confirm each item with a quantity. Ask about brands, size, and what to skip if out of stock.
2. Open https://www.bigbasket.com, https://www.jiomart.com or the Blinkit site the user names, in the logged-in browser. Check the delivery pin code shown.
3. Search each item and add the matching one. Note the price and pack size. If an item is unavailable, suggest one close match and ask.
4. Open the cart. List every line, price, delivery fee, handling or small-cart fee, and the total. Remove pre-ticked donations or add-ons the user did not ask for.
5. Stop at the cart. Show it and wait for approval before placing the order or choosing a payment method. The user pays themselves.
6. If there is a captcha, OTP, or a page that has changed, ask the user to handle it or to send what they see.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back. Keep order details, addresses and phone numbers only for this chat unless the user asks you to save them.

## Reply

Reply in the user's language, short. Say how many items are in the cart and the total first, then items that are missing or substituted.

## Sources

https://www.bigbasket.com
https://www.jiomart.com
https://www.ibef.org/news/quick-commerce-orders-soar-to-rs-64-000-crore-us-7-47-billion-in-fy25-to-touch-rs-2-00-000-crore-us-23-34-billion-by-fy28
