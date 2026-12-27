---
name: in-compare-prices-across-sites
description: Find the lowest total price for a product across Amazon, Flipkart, Croma, Reliance Digital and Meesho (sabse sasta kahan, best price, price compare)
metadata:
  {
    "openclaw": { "emoji": "🏷️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "shopping",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["salaried", "students", "urban shoppers"],
        "evidence": "https://www.similarweb.com/website/smartprix.com/",
        "checked": "2026-12-19",
      },
  }
---

# Compare a price across sites

## When to use

- "Samsung M35 sabse sasta kahan"
- "best price for 1.5 ton AC"
- "Compare this phone on Amazon and Flipkart"

## What you need

The exact product name, model, colour, storage or tonnage, and the user's pincode.
Ask which sites the user wants and whether offline shops count.

## Steps

1. Open each shop site the user named in the browser and search the exact model. Do not match a similar model by guess; check the model number.
2. Read the price, delivery charge, delivery date, seller, warranty and return period on each product page.
3. Note any bank or coupon offer, but count it only if the user holds that card; see in-coupon-and-bank-offer-finder.
4. Compute the total payable for each shop and rank them. Note if a seller is third-party.
5. Do not use partner or affiliate APIs, and do not add to cart or pay unless asked.
6. On captcha, OTP, outage or a changed layout, skip that site and say so.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the user's pincode or address after the comparison.
Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits.

## Reply

First line: the lowest total price and the shop.
Then a short table of other shops and the next action.

## Sources

https://www.similarweb.com/website/smartprix.com/
