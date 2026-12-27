---
name: in-mandi-price-compare-nearby
description: Rank mandis in a district or state by modal price for one crop so you can pick where to sell (mandi bhav, Agmarknet, gehu rate).
homepage: https://agmarknet.gov.in
metadata:
  {
    "openclaw": { "emoji": "⚖️" },
    "india":
      {
        "area": "farming",
        "access": "public_page",
        "languages": ["hi", "pa", "mr"],
        "users": ["farmers"],
        "evidence": "https://www.global-agriculture.com/india-region/agmarknet-and-e-nam-empower-farmers-with-real-time-mandi-price-information/",
        "checked": "2026-12-19",
      },
  }
---

# Compare nearby mandi prices

## When to use

- "mere district ke paas kis mandi mein gehu sabse mehnga hai"
- "Which mandi near Ludhiana pays most for wheat?"
- "Compare onion prices in Nashik district mandis"

## What you need

The crop (and variety if known), the state and district, and the date if not today.
The data.gov.in dataset needs the user's own free personal API key; ask for it, use it only for this request, and never show it back.

## Steps

1. Query the data.gov.in dataset 'Current Daily Price of Various Commodities from Various Markets (Mandi)' at https://data.gov.in/resource/current-daily-price-various-commodities-various-markets-mandi, filtered by state, district and commodity. Use the user's API key.
2. If the page shows only a 'Request API' prompt or returns no rows, say so and use the fallback: Agmarknet at https://agmarknet.gov.in in the browser, no login. Read the daily price report for the crop and state.
3. Sort the mandis by modal price, highest first. Show min, max and modal price and the arrival quantity per mandi, with the price date.
4. Distance: only if the user gives their village or town, estimate it roughly and say it is an estimate. Say that transport, commission and mandi fees can cancel a small price gap.
5. If some mandis have old dates, drop them and say so. If the data is missing or a page has changed, say that and link the page.

## Privacy

Do not keep the API key or the user's village after the chat.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Give the top three mandis with modal price and date first, then one line on cost and distance, then the data source.
Answer in the user's language.

## Sources

https://data.gov.in/resource/current-daily-price-various-commodities-various-markets-mandi
https://agmarknet.gov.in
https://data.gov.in
