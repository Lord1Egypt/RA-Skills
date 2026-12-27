---
name: in-farm-news-brief
description: Send a morning brief with weather, key mandi prices and scheme deadlines for the farmer's crop (mandi bhav, kheti khabar, daily brief).
homepage: https://mausam.imd.gov.in/
metadata:
  {
    "openclaw": { "emoji": "📰" },
    "india":
      {
        "area": "farming",
        "access": "public_page",
        "languages": ["hi", "mr", "te"],
        "users": ["farmers"],
        "evidence": "https://www.global-agriculture.com/india-region/agmarknet-and-e-nam-empower-farmers-with-real-time-mandi-price-information/",
        "checked": "2026-12-19",
      },
  }
---

# Daily farm news and price brief

## When to use

- "roz subah mandi bhav bhejo"
- "Send me a morning farm brief for onion in Nashik"
- "Dar roj sakali mandi bhav ani havaman sanga"

## What you need

The district, the crop or crops, the mandi, and the time of day for the brief.

## Steps

1. Fetch the district forecast: Open-Meteo (https://open-meteo.com/) for the next 2 days, with IMD district pages at https://mausam.imd.gov.in/ for any warning.
2. Fetch the mandi price for the crop from the Agmarknet or eNAM price pages the user prefers; read min, max, modal, unit and date. If you cannot reach them, say so.
3. For scheme deadlines, use only a deadline the user gave or an official page shows. Link https://pib.gov.in/PressReleasePage.aspx?PRID=2251543 for context on mandi prices; never invent deadlines.
4. Write the brief in four short lines: weather, rain risk, price with date, one action.
5. Schedule the daily brief only after the user says yes to the time.
6. If a source is down, send the brief without it and say which part is missing.

## Privacy

Keep only district, crop and send time, and only for the schedule the user agreed to.

## Reply

Answer in the user's language, under six lines. First line: today's key price and the rain risk. Then the action.

## Sources

https://mausam.imd.gov.in/
https://open-meteo.com/
https://www.global-agriculture.com/india-region/agmarknet-and-e-nam-empower-farmers-with-real-time-mandi-price-information/
