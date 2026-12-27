---
name: in-daily-panchang
description: Give tithi, nakshatra, yoga, karana, sunrise, sunset and moon phase for your city and date (aaj ka panchang, aaj ki tithi).
homepage: https://www.drikpanchang.com
metadata:
  {
    "openclaw": { "emoji": "📿" },
    "india":
      {
        "area": "festivals-culture",
        "access": "public_page",
        "languages": ["hi", "mr", "gu", "ta", "te", "en"],
        "users": ["elders", "nris", "salaried", "women"],
        "evidence": "https://www.drikpanchang.com/contribution/why-contribute-drik-panchang.html",
        "checked": "2026-12-19",
      },
  }
---

# Today's panchang

## When to use

- "aaj ka panchang"
- "today tithi in Pune"
- "आज की तिथि क्या है"

## What you need

The city (panchang times change by place) and the date; assume today if no date is given.
NRIs: ask for the city where they live.

## Steps

1. Find the city's latitude, longitude and time zone. If the city is ambiguous, ask which one.
2. Compute with the open ephemeris tool if one is set up (Swiss Ephemeris via pyswisseph, or the open-source drik-panchanga code at https://github.com/webresh/drik-panchanga). Pass only validated date, time and city values to any command, never raw user text.
3. Report tithi with its start and end time, nakshatra, yoga, karana, sunrise, sunset and moon phase. The Hindu day runs from sunrise, so give the tithi at sunrise first.
4. If no ephemeris tool is available, say you cannot compute it reliably and send the user to https://www.drikpanchang.com. Do not scrape that site: its terms forbid it.
5. Say the times are computed and may differ by a few minutes between panchangs. For rituals, tell the user to confirm with their pandit or a printed panchang.

## Privacy

Nothing personal is needed beyond the city. Do not keep it after the chat.

## Reply

Reply in the user's language. First line: tithi and paksha at sunrise, with the city and date.
Then nakshatra, yoga, karana, sunrise and sunset in short lines.

## Sources

https://www.drikpanchang.com
https://github.com/webresh/drik-panchanga
