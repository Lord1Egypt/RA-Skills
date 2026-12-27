---
name: in-mandi-price
description: Look up daily APMC mandi prices for Gujarat crops such as cotton, groundnut and cumin on Agmarknet (mandi bhav, Unjha jeera, kapas, APMC).
homepage: https://agmarknet.gov.in
metadata:
  {
    "openclaw": { "emoji": "🥜", },
    "india":
      {
        "area": "state-gujarat",
        "access": "public_page",
        "languages": ["gu", "hi", "en"],
        "users": ["farmers", "traders"],
        "evidence": "https://agmarknet.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Mandi price (APMC) lookup

## When to use

- "Unjha jeera bhav aaj no"
- "kapas no bhav Rajkot"
- "Aaj Rajkot mandi mein moongfali ka bhav kya hai?"

## What you need

The crop, the mandi or district and the state (Gujarat). Ask which mandi if the user did not say.

## Steps

1. Fetch the daily price report from https://agmarknet.gov.in with web_fetch. Pick Gujarat, the commodity and the market the user named.
2. Read the minimum, maximum and modal price per quintal and the arrival date as shown.
3. If you have the user's own free data.gov.in API key and the Agmarknet daily price resource, you may use it; otherwise use the web reports. Do not ask for the key in chat unless the user offers it.
4. If the market has no data for today, give the latest date available and say so.
5. Prices change by quality and day; tell the user to confirm with the mandi before selling.
6. If the page has changed or a field is missing, say so and point the user to the linked official page.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep the user's API key.

## Reply

Reply in the user's language (Gujarati, Hindi or English), short.
Put the key fact first, then the next action.

## Sources

https://agmarknet.gov.in
https://data.gov.in
