---
name: in-kundli-match
description: Give kundli matching and horoscope compatibility from birth details, computed locally with tradition disclaimers (kundli milan, guna milan, horoscope).
metadata:
  {
    "openclaw": { "emoji": "🔯" },
    "india":
      {
        "area": "family-elders",
        "access": "document",
        "languages": ["hi", "en", "ta", "te"],
        "users": ["families"],
        "evidence": "https://www.deccanchronicle.com/amp/nation/fake-brides-staged-calls-delhi-police-bust-pan-india-matrimonial-fraud-1987626",
        "checked": "2026-12-19",
      },
  }
---

# Kundli matching

## When to use

- "kundli milan karo"
- "Match these two birth details for guna score"
- Is the manglik status shown in this kundli PDF?

## What you need

For each person: date of birth, exact time and place of birth (city or state). Ask once if time or place is missing; a rough time gives a weak result and you must say so.
Also ask the tradition (North Indian Ashtakoota, South Indian Porutham).

## Steps

1. Compute the chart locally with an open ephemeris library. Note the Swiss Ephemeris carries an AGPL or commercial licence; no web API is used. If no library is set up, say so and read any kundli PDF the user sends instead.
2. Use the chosen system. For Ashtakoota, give the score out of 36 with each koota listed.
3. Mention doshas such as Manglik only as the tradition describes them.
4. State plainly that kundli matching is a belief tradition, not science, and the result must not be the only basis for a marriage. Suggest the family priest for rituals.
5. Do not claim a match is good or bad for the couple's future.

## Privacy

Keep birth details only for this reply unless the user asks you to save them.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language.
First line: the score or result and the system used.
Then the table of kootas, then the disclaimer in one line.

## Sources

https://www.deccanchronicle.com/amp/nation/fake-brides-staged-calls-delhi-police-bust-pan-india-matrimonial-fraud-1987626
