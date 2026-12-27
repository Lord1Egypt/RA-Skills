---
name: in-used-fair-price
description: Estimate a fair price for a used car or bike from make, model, age and kilometres (used car price, second hand bike price, resale value)
homepage: https://parivahan.gov.in/
metadata:
  {
    "openclaw": { "emoji": "📊" },
    "india":
      {
        "area": "vehicles",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["buyers", "sellers"],
        "evidence": "https://www.businesstoday.in/latest/economy/story/red-fort-blast-puts-spotlight-on-rc-transfer-delays-used-car-market-has-outgrown-regulation-say-dealers-502211-2025-11-14",
        "checked": "2026-12-19",
      },
  }
---

# Fair price of a used vehicle

## When to use

- "is gaadi ki sahi price kya hai"
- "Help me with this: fair price of used vehicle"

## What you need

Make, model, variant, fuel, year, kilometres driven, owner count, city, condition and any listing the user sends.
If something is missing, ask for it before starting.

## Steps

1. Ask for the details above. Ask the asking price if there is one.
2. There is no official price API. Estimate from the user's details and any listing text or screenshot the user sends. Do not scrape listing sites.
3. Give a range, not one number, and say what moves it: age, kilometres, owner count, accident history, tyre and service condition.
4. Compare the range with the asking price and say whether it looks high, fair or low. State that it is an estimate.
5. Suggest checks before paying: `in-used-check-before-buy` and a mechanic inspection.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep phone numbers or addresses from listings.

## Reply

Reply in the user's language, short, with the key fact first, then the next action.
Say what is unverified and tell the user to check the linked official page for fees, time limits and state rules.

## Sources

https://parivahan.gov.in/
