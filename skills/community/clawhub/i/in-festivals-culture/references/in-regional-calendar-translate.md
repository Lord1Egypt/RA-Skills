---
name: in-regional-calendar-translate
description: Convert an English date to Vikram Samvat, Saka, Tamil, Bengali, Malayalam or Hijri date (aaj ki hijri date, Tamil date, panchang).
homepage: https://aladhan.com/islamic-calendar-api
metadata:
  {
    "openclaw": { "emoji": "🗓️" },
    "india":
      {
        "area": "festivals-culture",
        "access": "public_page",
        "languages": ["hi", "ta", "bn", "ml", "ur"],
        "users": ["elders", "muslims", "nris"],
        "evidence": "https://www.drikpanchang.com/contribution/why-contribute-drik-panchang.html",
        "checked": "2026-12-19",
      },
  }
---

# Convert to regional calendar

## When to use

- "aaj ki hijri date"
- "Tamil date today"
- "Vikram Samvat year kya hai"

## What you need

The date (today if none), and which calendar: Hijri, Vikram Samvat, Saka, Tamil, Bengali or Malayalam.

## Steps

1. For Hijri, read the Aladhan docs at https://aladhan.com/islamic-calendar-api first; the page does not confirm the key requirement, so call it only if the docs allow it and otherwise compute locally with a tabular Islamic calendar.
2. For Saka and Vikram Samvat, compute locally. Saka year is the Gregorian year minus 78 from Chaitra 1 (about 22 March) and minus 79 before it. Vikram Samvat is the Gregorian year plus 57 from the Chaitra new year and plus 56 before it; Gujarat starts the year after Diwali. State which new-year rule you used.
3. For Tamil, Bengali and Malayalam solar calendars, compute from the Sun's sidereal sign entry (sankranti) in the user's region and give the month and day.
4. Label every Hijri date 'may be one day off, it depends on moon sighting'.
5. Give the month name in the target calendar, in the user's script if asked.

## Privacy

Do not keep personal details from the chat unless the user asks you to save them.
Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.

## Reply

Answer in the user's language, short, key fact first.
First line: the converted date with calendar name. Then the rule used and the one-day caution for Hijri.

## Sources

https://aladhan.com/islamic-calendar-api
https://www.drikpanchang.com/contribution/why-contribute-drik-panchang.html
