---
name: in-festival-date-lookup
description: Give the date of a named festival (Diwali, Pongal, Lohri, Bihu, Ugadi) for your city and year, or list a month's festivals (tyohar kab hai).
homepage: https://www.drikpanchang.com
metadata:
  {
    "openclaw": { "emoji": "📅" },
    "india":
      {
        "area": "festivals-culture",
        "access": "public_page",
        "languages": ["hi", "en", "mr", "ta", "te", "ml", "bn"],
        "users": ["everyone"],
        "evidence": "https://www.drikpanchang.com/contribution/why-contribute-drik-panchang.html",
        "checked": "2026-12-19",
      },
  }
---

# When is this festival, and festivals this month

## When to use

- "Diwali 2027 kab hai"
- "when is Ugadi next year"
- "ganesh chaturthi date"

## What you need

The festival name or the month, the year and the city (some dates depend on local sunrise or moonrise). Assume the next occurrence if no year is given.

## Steps

1. Match the name to the festival: Makar Sankranti, Pongal, Lohri, Bihu and Onam follow the sun or regional calendars; Diwali, Holi, Ugadi and Ganesh Chaturthi follow the lunar tithi.
2. Compute with the open ephemeris tool if one is set up (Swiss Ephemeris via pyswisseph, or the open-source drik-panchanga code at https://github.com/webresh/drik-panchanga). Pass only validated date, time and city values to any command, never raw user text.
3. For a month list, give each festival and vrat with its date and weekday, in date order.
4. If no ephemeris tool is available, say you cannot compute it reliably and send the user to https://www.drikpanchang.com. Do not scrape that site: its terms forbid it.
5. If a festival date varies by region or sect, give both dates and name the reason. Confirm with a local pandit or the state calendar.
6. Offer a calendar reminder only after the user says yes.

## Privacy

Nothing personal is needed beyond the city. Do not keep it after the chat.

## Reply

Reply in the user's language. First line: the festival, its date and weekday.
Then a note on regional differences, if any.

## Sources

https://www.drikpanchang.com
https://github.com/webresh/drik-panchanga
