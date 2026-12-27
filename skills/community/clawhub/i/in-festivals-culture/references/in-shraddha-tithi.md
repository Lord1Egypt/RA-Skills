---
name: in-shraddha-tithi
description: Find the shraddha tithi or barsi date of a family member from the death date, and the pitru paksha dates (barsi, shraddh, pitru paksha, tithi).
homepage: https://www.drikpanchang.com
metadata:
  {
    "openclaw": { "emoji": "🪔" },
    "india":
      {
        "area": "festivals-culture",
        "access": "public_page",
        "languages": ["hi", "mr", "bn", "ta", "te", "en"],
        "users": ["elders", "families", "nris"],
        "evidence": "https://www.drikpanchang.com/contribution/why-contribute-drik-panchang.html",
        "checked": "2026-12-19",
      },
  }
---

# Shraddha and pitru paksha dates

## When to use

- "Papa ki barsi kab hai"
- "Pitru paksha 2027 dates"
- "Shraddha tithi nikalna hai"

## What you need

The date of death (day, month, year), the time if known, the place, and the tradition (amanta or purnimanta, region).
Ask for the year the user wants the date for.

## Steps

1. Convert the death date to a tithi and paksha. The shraddha falls on the same tithi in the lunar month of death. Compute locally with an open ephemeris if one is available to you, for example the open-source code at https://github.com/webresh/drik-panchanga. Do not build shell commands from the user's text.
2. If you cannot compute, ask the user to open the daily panchang at https://www.drikpanchang.com for the year and send you a screenshot, then read the tithi from it. Do not scrape the site; its terms forbid it.
3. Give the date for the requested year, and the pitru paksha range when the user wants the general shraddha.
4. If the tithi runs across two days, or the sunrise and kutup timing is borderline, show both days and say the family priest decides which to observe.
5. Say the result depends on region and tradition, and ask the user to confirm with a priest or elder before fixing travel or bookings.
6. Offer a reminder with the `in-tithi-reminder` skill.

## Privacy

Do not keep the name of the deceased or the death date after the answer unless the user asks you to save it for a reminder.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language. First line: the date, the weekday and the tithi. Then the cross-check note and the priest confirmation.

## Sources

https://www.drikpanchang.com
https://github.com/webresh/drik-panchanga
https://www.drikpanchang.com/contribution/why-contribute-drik-panchang.html
