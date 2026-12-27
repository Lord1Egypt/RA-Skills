---
name: in-birthday-tithi
description: Convert an English birth date into the Hindu tithi birthday and its date this year (janmatithi, Hindu birthday, tithi birthday).
homepage: https://www.drikpanchang.com
metadata:
  {
    "openclaw": { "emoji": "🎂" },
    "india":
      {
        "area": "festivals-culture",
        "access": "public_page",
        "languages": ["hi", "en", "bn", "mr"],
        "users": ["elders", "parents"],
        "evidence": "https://www.drikpanchang.com/contribution/why-contribute-drik-panchang.html",
        "checked": "2026-12-19",
      },
  }
---

# Hindu birthday (janma tithi) in the coming year

## When to use

- "mere bete ka hindu birthday kab hai"
- "janmatithi 2027"
- "tithi birthday of 12 May 1998"

## What you need

The birth date, and the birth time and place if known (the tithi at sunrise or at birth can differ), and the year the user wants.
Ask which the family follows: the tithi at birth time or at sunrise.

## Steps

1. Compute the tithi and lunar month of the birth date with an open ephemeris tool (Swiss Ephemeris via pyswisseph, or the open-source drik-panchanga code at https://github.com/webresh/drik-panchanga) if the user has one set up. Pass only the validated date, time and place values, never raw user text, to any command.
2. Find the day in the requested year when the same tithi in the same lunar month falls at the user's city. If a tithi repeats or is skipped, say so and give both days.
3. If no ephemeris tool is available, say you cannot compute it reliably and send the user to https://www.drikpanchang.com to look it up. Do not scrape that site: its terms forbid it.
4. State that the result depends on the calendar tradition (amanta or purnimanta, local pandit's view) and ask the user to confirm the final date with their family priest.

## Privacy

Do not keep the user's birth details, family names, phone numbers or address beyond this chat unless they ask you to.
Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.

## Reply

Reply in the user's language. First line: the date this year and the tithi name, for example "Shukla Panchami".
Then the lunar month used, the method and the advice to confirm with a pandit.

## Sources

https://www.drikpanchang.com
https://github.com/webresh/drik-panchanga
