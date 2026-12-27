---
name: in-mandi-prices-rajasthan
description: Get today's mandi bhav for a crop at a Rajasthan mandi such as Kota or Jaipur (mandi price, sarson, wheat, Agmarknet).
homepage: https://agmarknet.gov.in
metadata:
  {
    "openclaw": { "emoji": "🌾" },
    "india":
      {
        "area": "state-rajasthan",
        "access": "public_page",
        "languages": ["hi", "en"],
        "users": ["farmers", "traders"],
        "evidence": "https://data.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Rajasthan mandi prices

## When to use

- "Kota mandi me sarson ka bhav kya hai"
- "Jaipur mandi bhav aaj ka"
- "Wheat price in Bhilwara mandi today"

## What you need

The crop and the mandi (or district). Ask if missing.

## Steps

1. Open https://agmarknet.gov.in with web_fetch and look up the state Rajasthan, the market and the commodity the user named.
2. As an open data route, use the Agmarknet dataset on https://data.gov.in; it needs a free API key. If the user has no key, say so and use the Agmarknet page.
3. Read min, max and modal price and the arrival date per quintal, as shown.
4. If the data is old or missing for that mandi, say the date of the last entry. The state portal https://rajkisan.rajasthan.gov.in may also carry mandi information.
5. If the sites are down or a captcha appears, say so and give the links; do not quote prices from memory.

## Privacy

No personal data is needed. Do not keep the user's API key in memory or files.

## Reply

Answer in the user's language.
First line: crop, mandi, modal price per quintal and date. Then min and max, and a note if the data is old.

## Sources

https://agmarknet.gov.in
https://data.gov.in
https://rajkisan.rajasthan.gov.in
