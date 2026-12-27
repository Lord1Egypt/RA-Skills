---
name: in-gurpurab-dates
description: Give Sikh festival dates, nagar kirtan and gurdwara langar info (Gurpurab, Baisakhi, Guru Nanak Jayanti, Nanakshahi calendar).
homepage: https://sgpc.net
metadata:
  {
    "openclaw": { "emoji": "🙏" },
    "india":
      {
        "area": "festivals-culture",
        "access": "public_page",
        "languages": ["pa", "hi", "en"],
        "users": ["families", "sikhs"],
        "evidence": "https://www.drikpanchang.com/contribution/why-contribute-drik-panchang.html",
        "checked": "2026-12-19",
      },
  }
---

# Gurpurab, Baisakhi, Guru Nanak Jayanti

## When to use

- "Gurpurab kab hai"
- "Baisakhi 2027 date"
- "ਗੁਰਪੁਰਬ ਕਦੋਂ ਹੈ"

## What you need

The festival and the year, and the city if the user wants a nearby gurdwara programme.

## Steps

1. Open the SGPC site https://sgpc.net and find its calendar or notices for the festival date. Gurpurabs in India are mostly set by the SGPC calendar based on the lunar calendar, so the Gregorian date shifts each year.
2. Cross-check lunar dates with a computed tithi, using the open ephemeris tool if one is set up (Swiss Ephemeris via pyswisseph, or the open-source drik-panchanga code at https://github.com/webresh/drik-panchanga). Pass only validated date, time and city values to any command, never raw user text.
3. Baisakhi usually falls on 13 or 14 April; confirm the year's date on the SGPC page.
4. Nagar kirtan routes and langar timings are set by each gurdwara committee. Never invent them; ask the user to call or check the local gurdwara notice or its page.
5. If the SGPC site is down or changed, say so and give only a computed date with a note to confirm.

## Privacy

Nothing personal is needed beyond the city. Do not keep it after the chat.

## Reply

Reply in the user's language, including Punjabi if asked. First line: the festival and its date.
Then a note that the local gurdwara sets the programme and langar.

## Sources

https://sgpc.net
