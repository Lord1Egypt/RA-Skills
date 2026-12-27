---
name: in-coupon-and-bank-offer-finder
description: Find which card, bank or UPI offer gives the lowest price on a cart (HDFC card offer, best card for this phone, bank offer, coupon code)
metadata:
  {
    "openclaw": { "emoji": "🎟️" },
    "india":
      {
        "area": "shopping",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["salaried", "students"],
        "evidence": "https://www.reddit.com/r/CreditCardsIndia/",
        "checked": "2026-12-19",
      },
  }
---

# Best card or bank offer for a purchase

## When to use

- "HDFC card pe kya offer hai"
- "best card to pay for this phone"
- "Which card gives the best discount on this cart?"

## What you need

The product and price, the shop, and the list of the user's cards and UPI apps (bank and card name only).
Never ask for card numbers.

## Steps

1. Take the cart price and the shop from the user's message or screenshot.
2. Read the offers the user pasted or screenshotted from the shop's checkout or offers page. Note the discount, cap, minimum spend, valid dates and card type.
3. Check each offer against the user's cards; drop any that do not apply, such as credit card only or a different bank.
4. Compute the final price for each usable offer and rank them. Count a no-cost EMI only if the interest saving is shown; see in-emi-and-bnpl-explain.
5. Tell the user to read the bank's own terms page for the offer before paying; if you cannot see it, say to check it.
6. The community page linked below is only for ideas; do not treat it as a source of fact.

## Privacy

Never keep card numbers, CVV or bank details; keep only the bank and card name while comparing.
Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits.

## Reply

First line: the best card and the final price.
Then the runner-up and the next action.

## Sources

https://www.reddit.com/r/CreditCardsIndia/
