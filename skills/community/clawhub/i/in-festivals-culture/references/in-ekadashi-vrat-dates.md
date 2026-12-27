---
name: in-ekadashi-vrat-dates
description: Give upcoming ekadashi, pradosh, sankashti chaturthi, purnima, amavasya dates and parana time (agli ekadashi kab hai, vrat dates).
homepage: https://www.drikpanchang.com
metadata:
  {
    "openclaw": { "emoji": "🌙" },
    "india":
      {
        "area": "festivals-culture",
        "access": "public_page",
        "languages": ["hi", "mr", "gu", "ta", "te"],
        "users": ["elders", "women"],
        "evidence": "https://www.drikpanchang.com/contribution/why-contribute-drik-panchang.html",
        "checked": "2026-12-19",
      },
  }
---

# Ekadashi and vrat calendar

## When to use

- "agli ekadashi kab hai"
- "sankashti chaturthi moonrise time"
- "amavasya date"

## What you need

The vrat (ekadashi, pradosh, sankashti, purnima, amavasya), the city and the month or "next". Ask the city if missing.

## Steps

1. Compute the dates with the open ephemeris tool if one is set up (Swiss Ephemeris via pyswisseph, or the open-source drik-panchanga code at https://github.com/webresh/drik-panchanga). Pass only validated date, time and city values to any command, never raw user text.
2. For ekadashi, give the tithi start and end and the day it is observed; note if the tithi spans two days, and give the parana (fast-breaking) window the next morning after sunrise and before the end of dwadashi rules allow.
3. For sankashti chaturthi, give the moonrise time for the city. For pradosh, give the evening window after sunset.
4. If no ephemeris tool is available, say you cannot compute it reliably and send the user to https://www.drikpanchang.com. Do not scrape that site: its terms forbid it.
5. Sects differ (Smarta and Vaishnava dates can differ by a day). Say which you computed and ask the user to confirm with their pandit.
6. Offer to set a reminder for the day before; create it only after the user says yes.

## Privacy

Do not keep the user's city beyond this chat unless they agree to reminders.

## Reply

Reply in the user's language. First line: the vrat name, date and weekday.
Then the tithi timings, the parana or moonrise time, and the confirm-with-pandit note.

## Sources

https://www.drikpanchang.com
https://github.com/webresh/drik-panchanga
