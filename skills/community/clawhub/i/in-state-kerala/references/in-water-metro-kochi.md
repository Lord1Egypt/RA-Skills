---
name: in-water-metro-kochi
description: Explain Kochi Metro and Water Metro timings, fares and ticket steps from the official site (Kochi Metro last train, Water Metro fare, Vyttila, KMRL).
homepage: https://kochimetro.org
metadata:
  {
    "openclaw": { "emoji": "🚇" },
    "india":
      {
        "area": "state-kerala",
        "access": "document",
        "languages": ["ml", "en"],
        "users": ["commuters", "tourists"],
        "evidence": "https://kochimetro.org",
        "checked": "2026-12-19",
      },
  }
---

# Kochi Metro and Water Metro guide

## When to use

- "Kochi metro last train"
- "Water Metro Vyttila fare"
- "കൊച്ചി മെട്രോ അവസാന ട്രെയിൻ എപ്പോഴാണ്?"
- The user sends a screenshot or photo of a timetable, fare chart or ticket and asks what it means.

## What you need

The station or terminal names, the direction or route, and the day (weekday, Sunday or holiday).
If the user sends a timetable or ticket image, read it first.

## Steps

1. Ask for the start and end station or Water Metro terminal and the travel day, if missing.
2. If the user sent a timetable, fare chart or ticket, read the timings, fare and validity from it and answer from that.
3. Otherwise open https://kochimetro.org, which carries the public Kochi Metro and Water Metro information, and find the timetable and fare pages.
   There is no documented API, so read the page text only.
4. Give the timing or fare shown on the page for the user's route and day, and say the page date if it shows one.
5. If the page is down, has changed, or shows a captcha, do not guess.
   Give the link and ask the user to check the timetable and fare there.
6. Never invent a fare, first or last service time, or a helpline number.
   Timings change on holidays and special days, so tell the user to confirm on the site before travel.
7. For ticket buying, point to the options listed on the official site.
   Do not buy a ticket or enter payment details for the user.

## Privacy

Do not keep ticket numbers, phone numbers or card details.
Keep only the route and time the user asked about, and only while answering.

## Reply

Reply in the user's language, Malayalam or English.
First line: the answer, such as the last service time or the fare for the route.
Then one line on what to confirm on the official site.

## Sources

https://kochimetro.org
