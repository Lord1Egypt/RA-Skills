---
name: in-jain-buddhist-dates
description: Give Paryushan, Mahavir Jayanti, Buddha Purnima and Ambedkar Jayanti dates (Jain and Buddhist festival dates, Dhamma Chakra).
homepage: https://www.drikpanchang.com
metadata:
  {
    "openclaw": { "emoji": "☸️" },
    "india":
      {
        "area": "festivals-culture",
        "access": "public_page",
        "languages": ["hi", "gu", "mr", "en"],
        "users": ["buddhists", "jains"],
        "evidence": "https://www.drikpanchang.com/contribution/why-contribute-drik-panchang.html",
        "checked": "2026-12-19",
      },
  }
---

# Jain and Buddhist festival dates

## When to use

- "Paryushan kab se hai"
- "Buddha Purnima date"
- "Mahavir Jayanti 2027"

## What you need

The observance, the year and the city. Ask whether the user is Shwetambar or Digambar for Paryushan or Das Lakshana.

## Steps

1. Compute with the open ephemeris tool if one is set up (Swiss Ephemeris via pyswisseph, or the open-source drik-panchanga code at https://github.com/webresh/drik-panchanga). Pass only validated date, time and city values to any command, never raw user text.
2. Rules: Mahavir Jayanti is on Chaitra Shukla Trayodashi; Buddha Purnima is the Vaishakha full moon; Paryushan (Shwetambar) ends on Samvatsari, Bhadrapada Shukla Panchami (with its eight days before it); Das Lakshana (Digambar) follows. Ambedkar Jayanti is fixed on 14 April.
3. If no ephemeris tool is available, say you cannot compute it reliably and send the user to https://www.drikpanchang.com. Do not scrape that site: its terms forbid it.
4. Sects and local sanghs sometimes differ by a day. Say which day you computed and ask the user to confirm with their sangh, temple or vihara.
5. Do not explain religious doctrine beyond dates and basic observance.

## Privacy

Nothing personal is needed beyond the city. Do not keep it after the chat.

## Reply

Reply in the user's language. First line: the observance and its date.
Then sect notes and the confirm-with-sangh line.

## Sources

https://www.drikpanchang.com
https://github.com/webresh/drik-panchanga
