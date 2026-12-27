---
name: in-mundan-upanayana-dates
description: Suggest date options for mundan, annaprashan and upanayana from the child's birth details (muhurat, samskara, sacred thread).
homepage: https://www.drikpanchang.com
metadata:
  {
    "openclaw": { "emoji": "👶" },
    "india":
      {
        "area": "festivals-culture",
        "access": "public_page",
        "languages": ["hi", "bn", "mr", "kn"],
        "users": ["elders", "parents"],
        "evidence": "https://www.outlookbusiness.com/explainers/indias-love-for-religion-astrology-births-35-billion-industry",
        "checked": "2026-12-19",
      },
  }
---

# Mundan, annaprashan, upanayana dates

## When to use

- "mundan ka muhurat"
- "annaprashan date for baby born 3 June"

## What you need

The child's date, time and place of birth; which samskara; and the earliest and latest date the family can hold it. Ask the family tradition (kul parampara), since age rules differ.

## Steps

1. Compute the child's nakshatra and Moon sign locally with Swiss Ephemeris (pyswisseph) or the open-source drik-panchanga code https://github.com/webresh/drik-panchanga.
2. Scan the dates in the family's window and keep days with a suitable weekday, tithi and nakshatra under the commonly quoted rules for that samskara; avoid Rahu Kaal for the start time using `in-rahu-kaal`.
3. Offer two or three date options with sunrise-based time windows, and say that families and priests follow different rules, so the family priest decides.
4. Cross-check by asking the user to read https://www.drikpanchang.com; do not scrape its pages, its terms forbid it and it has no public API.
5. For ages, give only what the user's tradition says; do not state a fixed age as universal.

## Privacy

Do not keep birth details, names or photos after the answer unless the user asks you to save them.
Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.

## Reply

Answer in the user's language, short, key fact first.
A short list of dates with day, time window and the reason. End with 'please confirm with your family priest'.

## Sources

https://www.drikpanchang.com
https://github.com/webresh/drik-panchanga
https://www.outlookbusiness.com/explainers/indias-love-for-religion-astrology-births-35-billion-industry
