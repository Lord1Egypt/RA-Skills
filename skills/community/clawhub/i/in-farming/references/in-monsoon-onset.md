---
name: in-monsoon-onset
description: Monsoon arrival status and rainfall deficit or excess for your district from IMD and Open-Meteo (monsoon kab aayega, barish, mausam).
homepage: https://open-meteo.com/
metadata:
  {
    "openclaw": { "emoji": "🌧️" },
    "india":
      {
        "area": "farming",
        "access": "public_page",
        "languages": ["hi", "ml", "mr"],
        "users": ["farmers", "public"],
        "evidence": "https://mausam.imd.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Monsoon progress for my district

## When to use

- "monsoon kab aayega mere jile mein"
- "Has the monsoon reached my district yet?"
- "Is rainfall this season less than normal?"

## What you need

The district and state, and the village or town if known.
No login is needed.

## Steps

1. Open https://mausam.imd.gov.in/ with web_fetch and read the latest monsoon onset and progress notice for the user's state or region. Quote the official onset date if given.
2. For recent and forecast rainfall in the district, use the free Open-Meteo API at https://open-meteo.com/ with the district's coordinates. Use its precipitation values; say they are model data, not IMD's official figure.
3. Compare rain to date with normal if the IMD page gives district or sub-division departure. If it does not, say that and do not invent a normal.
4. Say clearly which facts are from IMD and which are from Open-Meteo.
5. For sowing advice, point to the district agromet advisory on the IMD site and to the local Krishi Vigyan Kendra; do not give a sowing date yourself.
6. If a page is down or changed, say so and link it.

## Privacy

Do not keep the user's location after the chat.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Say the onset status in one line (arrived on a date or not yet), then the rain so far, then the next action.
Answer in the user's language.

## Sources

https://mausam.imd.gov.in/
https://open-meteo.com/
