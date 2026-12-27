---
name: in-price-history-check
description: Check a product's price history to see if a sale discount is real (price history, fake discount, Keepa, Buyhatke, Big Sale)
homepage: https://buyhatke.com
metadata:
  {
    "openclaw": { "emoji": "📉", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "shopping",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["salaried", "students", "shoppers"],
        "evidence": "https://www.deccanherald.com/business/designed-to-deceive-hidden-traps-of-the-internet-economy-3650310",
        "checked": "2026-12-19",
      },
  }
---

# Is this a real discount

## When to use

- "Is this deal real?"
- "iPhone ka price pehle kitna tha?"
- "Ye discount asli hai ya fake?"

## What you need

The product link from Amazon or Flipkart or another shop, or the model name and the current price. The OpenClaw browser opens public tracker pages.

## Steps

1. Open the product link and note the title, seller, current price, shown MRP, and discount percent.
2. Open a price tracker such as https://buyhatke.com in the browser and search with the product link. Keepa at https://keepa.com needs a paid key, so use it only if the user has one. There is no open official API for India.
3. Read the lowest, highest and typical price over the period shown, and when the lowest happened.
4. Compare: if the current price is near or above the typical price, the discount is mostly from a high MRP. Say it plainly. Do not call a seller dishonest.
5. If the tracker has no data or the page asks for a captcha, tell the user and ask for a screenshot of the chart instead.
6. Mention bank offers and delivery fees that change the final price, and offer `in-festival-sale-planner` to set a target price.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back. Keep order details, addresses and phone numbers only for this chat unless the user asks you to save them.

## Reply

Reply in the user's language, short. Say whether the price is low, normal or high compared with history first, with the numbers, then the advice to buy or wait as a suggestion, not a promise.

## Sources

https://buyhatke.com
https://keepa.com
https://www.deccanherald.com/business/designed-to-deceive-hidden-traps-of-the-internet-economy-3650310
