---
name: in-farm-weather
description: Give a 5-day weather and rain forecast for the farm's district or village (kal baarish, mausam, rain forecast, IMD).
homepage: https://open-meteo.com/
metadata:
  {
    "openclaw": { "emoji": "⛅" },
    "india":
      {
        "area": "farming",
        "access": "public_page",
        "languages": ["hi", "mr", "te", "ta"],
        "users": ["farmers"],
        "evidence": "https://mausam.imd.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Weather forecast for my farm

## When to use

- "kal baarish hogi kya"
- "next 5 days rain Nashik"
- "Maza bhagat paus kevha yeil?"

## What you need

The village or district and state. Ask for it if missing.

## Steps

1. Find the place's coordinates by name and fetch the 5-day forecast from Open-Meteo (https://open-meteo.com/), which is a free no-key API for non-commercial use. Read the Open-Meteo documentation on that site for the exact request format.
2. Read per day: rain probability, rainfall amount, min and max temperature, wind.
3. Cross-check warnings on the IMD page https://mausam.imd.gov.in/. IMD has no API for individuals; if the page lists a warning for the district, quote it.
4. If the sources differ, say so and tell the user IMD is the official source.
5. If a service is down or the place is not found, say so and ask for the nearest town.

## Privacy

Keep only the place name for this chat.

## Reply

Answer in the user's language. First line: rain yes or no for the next day with the chance in percent. Then one short line per day.

## Sources

https://mausam.imd.gov.in/
https://open-meteo.com/
