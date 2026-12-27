---
name: in-agromet-advisory
description: Explain the IMD Gramin Krishi Mausam Sewa district agromet advisory in plain words (agromet advisory, GKMS, Meghdoot, kheti salah).
homepage: https://www.imdagrimet.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🌦️" },
    "india":
      {
        "area": "farming",
        "access": "document",
        "languages": ["hi", "mr", "or", "bn"],
        "users": ["farmers"],
        "evidence": "https://mausam.imd.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# District agromet advisory

## When to use

- "is hafte kheti ke liye kya salah hai"
- "What does this week's agromet advisory say for my district?"
- The user forwards an IMD advisory PDF or a Meghdoot app screenshot.

## What you need

The district and state, the crop and its stage if known, or the advisory PDF/screenshot the user has.

## Steps

1. If the user sent the bulletin, read it and skip to step 4.
2. Otherwise open https://mausam.imd.gov.in/ and look for the agromet or Gramin Krishi Mausam Sewa advisory for the user's state and district. Bulletins are PDFs; there is no API.
3. The Meghdoot app is the IMD mobile channel for the same advisories; point the user to it if the site does not show their district.
4. Pull out: valid dates, rainfall and temperature outlook, and the advice for each crop and stage. Keep only the crops the user grows.
5. The old agromet site https://www.imdagrimet.gov.in/ could not be reached when checked; do not rely on it.
6. If the page is down, changed or has no bulletin for the district, say so and ask the user to send the PDF or check the page later. Do not guess a forecast.

## Privacy

Do not keep Aadhaar, PAN, bank account or phone numbers from documents the user sends.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Keep only crop, district and dates if the user agrees to reminders.

## Reply

Answer in the user's language. First line: the dates the advisory covers and the one action that matters (for example, delay spraying). Then short points per crop. Say the bulletin is IMD's and may change.

## Sources

https://mausam.imd.gov.in/
