---
name: in-welfare-market-prices
description: Find today's APMC mandi prices for crops in Pune, Nashik and Lasalgaon (mandi bhav, kanda bhav, APMC rate, Agmarknet, onion price).
homepage: https://agmarknet.gov.in
metadata:
  {
    "openclaw": { "emoji": "🌾", },
    "india":
      {
        "area": "state-maharashtra",
        "access": "public_page",
        "languages": ["mr", "hi", "en"],
        "users": ["farmers"],
        "evidence": "https://agmarknet.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Mandi prices (APMC)

## When to use

- "kanda bhav aaj"
- "Aaj Lasalgaon mandi mein pyaaz ka bhav kya hai?"
- "Today's tomato rate in Pune APMC"

## What you need

The crop, the mandi or district (for example Pune, Nashik, Lasalgaon), and the date if not today.
Ask for any missing one.

## Steps

1. Open the Agmarknet public price pages at https://agmarknet.gov.in with web_fetch and find the price report for the state Maharashtra, the crop and the market.
2. Read for each row: market, variety, arrival, minimum price, maximum price and modal price, and the price date. Prices are usually per quintal; confirm the unit on the page.
3. If there is no row for the date, say the market reported no price that day and show the latest date available.
4. If the page is down, asks for a captcha or its layout has changed, say so and link the page. Do not use another site's numbers as official.
5. The data.gov.in Agmarknet API needs a free personal API key. Use it only if the user has given a key; never ask for company registration.
6. Do not predict prices or advise when to sell. Only report the posted rates.

## Privacy

Nothing personal is needed. Do not store the user's phone number or farm details.

## Reply

Reply in the user's language (Marathi, Hindi or English).
First line: crop, market and modal price with date and unit. Then minimum and maximum, then a note if the data is old.

## Sources

https://agmarknet.gov.in
