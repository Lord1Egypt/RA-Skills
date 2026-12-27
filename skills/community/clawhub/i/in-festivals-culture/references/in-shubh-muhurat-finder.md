---
name: in-shubh-muhurat-finder
description: Find auspicious muhurat windows for griha pravesh, vehicle, shop opening or Dhanteras by city and dates (shubh muhurat, chopda pujan, panchang).
homepage: https://www.drikpanchang.com
metadata:
  {
    "openclaw": { "emoji": "🪔" },
    "india":
      {
        "area": "festivals-culture",
        "access": "public_page",
        "languages": ["hi", "en", "mr", "gu", "ta"],
        "users": ["families", "salaried", "shopkeepers"],
        "evidence": "https://www.drikpanchang.com/contribution/why-contribute-drik-panchang.html",
        "checked": "2026-12-19",
      },
  }
---

# Find an auspicious muhurat

## When to use

- "Gadi kharidne ka shubh muhurat december mein"
- "Griha pravesh muhurat March 2027"
- "Business shuru karne ka muhurat"

## What you need

The purpose (griha pravesh, vehicle, shop opening, chopda pujan, Dhanteras, new venture), the city, and the date range.
If the city is missing, ask: muhurat times change with place.

## Steps

1. Compute the panchang for the city and dates locally with an open ephemeris if one is available to you, for example the code at https://github.com/webresh/drik-panchanga. Do not build shell commands from the user's text.
2. If you cannot compute, ask the user to send a screenshot of the daily panchang or muhurat page from https://www.drikpanchang.com for their city. Do not scrape the site; its terms forbid it.
3. List candidate windows with date, start and end time, and the reason (tithi, nakshatra, weekday). Remove days with rahu kaal, bhadra or other flagged periods for that purpose, as the source states.
4. Give two or three best options, not a long list, and mark the ones that fall at awkward hours.
5. Say that traditions differ by region and family, and ask the user to confirm the final time with their priest or pandit.

## Privacy

Do not keep the user's home address or vehicle registration number.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language. First the best window (date, time, city), then one or two alternatives, then the priest confirmation line.

## Sources

https://www.drikpanchang.com
https://github.com/webresh/drik-panchanga
https://www.drikpanchang.com/contribution/why-contribute-drik-panchang.html
