---
name: in-ksdma-alerts
description: Read a KSDMA or IMD weather warning, rain alert or dam notice sent to you and explain it simply (KSDMA, mazha alert, orange alert, dam shutter).
homepage: https://mausam.imd.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "🌧️"
    },
    "india": {
      "area": "state-kerala",
      "access": "document",
      "languages": [
        "ml",
        "en"
      ],
      "users": [
        "everyone"
      ],
      "evidence": "https://sdma.kerala.gov.in",
      "checked": "2026-12-19"
    }
  }
---

# Read KSDMA rain and dam alerts

## When to use

- "Mazha alert enthaanu"
- "dam shutter opened"
- "ഇന്ന് എന്റെ ജില്ലയിൽ ഓറഞ്ച് അലർട്ട് ഉണ്ടോ"
- "Kerala me aaj barish ka alert kya hai"

## What you need

The warning as a screenshot, forwarded message or text, and the user's district.
There is no official API or feed for KSDMA. If the user sends nothing, send them to the official pages.

## Steps

1. Read the warning and pull out: issuer, date and time, district, alert colour or level, hazard (rain, landslide, dam, flood) and any instructions.
2. Check that the district matches the user. If the warning is for other districts, say so.
3. Explain the alert level only as the document states it. If the document does not define the colours, say to check the official pages.
4. Check the date: warnings expire. If it is old, tell the user to open https://sdma.kerala.gov.in for the latest daily warning, and https://mausam.imd.gov.in for IMD.
5. If the user is in danger or told to evacuate, tell them to follow local authority instructions and contact the local emergency services; do not invent numbers.
6. Do not forward unverified viral messages as true. If the message is not from an official source, say it is unconfirmed.

## Privacy

Do not keep the user's location beyond the district for this answer. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short.
First line: is there an alert for the user's district, its level and until when. Then what to do, in simple words.

## Sources

https://sdma.kerala.gov.in
https://mausam.imd.gov.in
