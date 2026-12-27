---
name: in-kundli-generate
description: Make a Vedic birth chart (lagna, rashi, nakshatra, dasha) from date, time and place of birth as an image or PDF (meri kundli, janam kundali).
homepage: https://pypi.org/project/PyJHora/
metadata:
  {
    "openclaw": { "emoji": "🔮" },
    "india":
      {
        "area": "festivals-culture",
        "access": "public_page",
        "languages": ["hi", "en", "bn", "ta", "te"],
        "users": ["nris", "parents", "women", "youth"],
        "evidence": "https://india.entrepreneur.com/business-news/astro-economy-a-usd-165-mn-market-intense-competition-and-jios-arrival",
        "checked": "2026-12-19",
      },
  }
---

# Generate a kundli (birth chart)

## When to use

- "meri kundli banao"
- "janam kundali 12/05/1998 4:30 pm Lucknow"
- "generate birth chart"

## What you need

Date of birth, time of birth (as exact as possible) and place of birth.
Ask for each missing item and whether the time is exact; a wrong time changes the lagna.

## Steps

1. Compute the chart locally with Swiss Ephemeris (AGPL licence) or the PyJHora library, https://pypi.org/project/PyJHora/, if the user has one set up. Pass only validated numbers and a resolved place, never raw user text, to any command.
2. Find the birth place's latitude, longitude and time zone (India uses IST; note old-time exceptions for births before 1970 only if the user knows them).
3. Report lagna, moon rashi, nakshatra and pada, planet positions by rashi and house, and the current mahadasha and antardasha.
4. Render the chart as an image or PDF if a tool is available; otherwise give a table in text.
5. Hosted APIs (Prokerala, https://api.prokerala.com, and AstrologyAPI, https://astrologyapi.com) need a signup and a key. Use one only if the user has a key; check its free limits first.
6. Add: "This is a calculation for tradition and interest, not advice." Do not predict health, death, marriage or money, and do not suggest stones or poojas.

## Privacy

Birth details are sensitive. Do not keep them beyond this chat unless the user asks you to, and do not send them to a hosted API without the user's yes.
Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.

## Reply

Reply in the user's language. First line: lagna, rashi and nakshatra.
Then the planet table or the file, the dasha, and the note on birth-time accuracy.

## Sources

https://pypi.org/project/PyJHora/
https://api.prokerala.com
https://astrologyapi.com
