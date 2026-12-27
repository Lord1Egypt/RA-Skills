---
name: in-mandi-price-today
description: Today's modal, min and max price and arrivals of a crop in a named mandi from Agmarknet (aaj ka mandi bhav, pyaaz rate, soybean bhav).
homepage: https://agmarknet.gov.in
metadata:
  {
    "openclaw": { "emoji": "💹" },
    "india":
      {
        "area": "farming",
        "access": "public_page",
        "languages": ["hi", "mr", "gu", "te"],
        "users": ["farmers", "traders"],
        "evidence": "https://www.global-agriculture.com/india-region/agmarknet-and-e-nam-empower-farmers-with-real-time-mandi-price-information/",
        "checked": "2026-12-19",
      },
  }
---

# Mandi price today

## When to use

- "aaj Indore mandi mein soybean ka bhav kya hai"
- "pyaaz ka rate Lasalgaon"
- "Today's tomato price in Kolar mandi"

## What you need

The crop, the mandi name and state.
The data.gov.in dataset needs the user's own free personal API key; ask for it, use it only for this request, and never show it back.

## Steps

1. Query the data.gov.in dataset 'Current Daily Price of Various Commodities from Various Markets (Mandi)' at https://data.gov.in/resource/current-daily-price-various-commodities-various-markets-mandi, filtered by state, market and commodity. Use the user's API key.
2. If the resource page shows only a 'Request API' prompt, the key fails or data is old, use the fallback: Agmarknet 2.0 at https://agmarknet.gov.in in the browser, no login. Choose the commodity, state and market.
3. Read: arrival date, variety, arrivals, min, max and modal price. Prices are usually per quintal; say the unit shown.
4. If today has no row, use the latest date and say the date. Many mandis do not report on holidays or off days.
5. If the mandi name is not found, offer the closest names in the same district. If the site is down or changed, say so and link it.

## Privacy

Do not keep the API key after the chat.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Say the modal price with unit and date first, then min, max and arrivals. Do not predict prices.
Answer in the user's language.

## Sources

https://data.gov.in/resource/current-daily-price-various-commodities-various-markets-mandi
https://agmarknet.gov.in
https://data.gov.in
