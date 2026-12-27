---
name: in-mandi-price-trend
description: Show the 7, 30 and 90 day mandi price trend for a crop and flag seasonal highs (mandi rate pichle mahine, hold or sell, Agmarknet).
homepage: https://agmarknet.gov.in
metadata:
  {
    "openclaw": { "emoji": "📈" },
    "india":
      {
        "area": "farming",
        "access": "public_page",
        "languages": ["hi", "en", "mr"],
        "users": ["farmers", "traders"],
        "evidence": "https://www.global-agriculture.com/india-region/agmarknet-and-e-nam-empower-farmers-with-real-time-mandi-price-information/",
        "checked": "2026-12-19",
      },
  }
---

# Mandi price trend and best time to sell

## When to use

- "tomato ka rate pichle mahine kaisa raha"
- "should I hold my onion stock"
- "Soybean ka bhav kya badh raha hai?"

## What you need

The crop, the mandi and state, and the period (7, 30 or 90 days).
The data.gov.in dataset needs the user's own free personal API key; ask for it, use it only for this request, and never show it back.
If the user has storage and cost limits, ask for them.

## Steps

1. Fetch the daily series from the data.gov.in dataset at https://data.gov.in/resource/current-daily-price-various-commodities-various-markets-mandi for the crop and mandi, day by day, with the user's API key. Cross-check with the Agmarknet reports at https://agmarknet.gov.in.
2. If history is missing for some days, say so. With the user's agreement, keep a small local list of the dates and modal prices you fetched so the next trend is fuller; keep nothing else.
3. Work out the modal price now, the change over the period in percent, and the highest and lowest day. Compare with the same period last year if the data has it.
4. Say if the price is near the top or bottom of the period. Say what could not be known: weather, arrivals and demand change quickly.
5. Do not tell the user to sell or hold as a certainty. Show the numbers and the storage cost question, and suggest the user also ask the local mandi or Krishi Vigyan Kendra.
6. If the data source fails, say so and link Agmarknet.

## Privacy

Keep only date, crop, mandi and price in any local list; no personal details.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Say the trend in one line (up, down or flat, with percent), then the high and low, then the caution.
Answer in the user's language.

## Sources

https://agmarknet.gov.in
https://data.gov.in/resource/current-daily-price-various-commodities-various-markets-mandi
https://data.gov.in
