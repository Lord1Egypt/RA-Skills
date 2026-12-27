---
name: in-coconut-rubber-price
description: Read today's rubber, coconut and pepper rates from the Rubber Board and Agmarknet pages (rubber vila, thengu vila, coconut price)
homepage: https://agmarknet.gov.in
metadata:
  {
    "openclaw": {"emoji": "🥥"},
    "india":
      {
        "area": "state-kerala",
        "access": "document",
        "languages": ["ml", "en"],
        "users": ["farmers"],
        "evidence": "https://rubberboard.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Coconut, rubber and rate

## When to use

- "Rubber vila indu?"
- "thengu vila"
- "ഇന്നത്തെ റബ്ബർ വില എത്രയാണ്?"

## What you need

The commodity (rubber, coconut, pepper), the grade or market if the user cares, and optionally a photo or text of a rate sheet.

## Steps

1. If the user sent a rate sheet, photo or message, read the prices from it first, with its date.
2. Otherwise open the Rubber Board daily price page from https://rubberboard.gov.in with web_fetch and read the latest rubber rates: grade, price and date.
3. For coconut or pepper and market-wise prices, open https://agmarknet.gov.in and read the Kerala markets for the commodity. No API is verified, so read the public page only.
4. Always give the date of the price. If the page is old, down or changed, say so and give the link instead of a number.
5. Prices change daily and by market; tell the user to confirm at the buying point before selling. Do not predict prices.

## Privacy

Do not keep personal details from the user's documents beyond this task. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: commodity, price and date, in rupees per the unit the page uses. Then other grades or markets, then the source.

## Sources

https://rubberboard.gov.in
https://agmarknet.gov.in
