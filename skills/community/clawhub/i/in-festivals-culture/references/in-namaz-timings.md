---
name: in-namaz-timings
description: Give daily namaz times, sehri and iftar times for a city in Ramzan (azaan, Fajr, Maghrib, Ramzan timetable).
homepage: https://aladhan.com/prayer-times-api
metadata:
  {
    "openclaw": { "emoji": "🕌" },
    "india":
      {
        "area": "festivals-culture",
        "access": "public_page",
        "languages": ["ur", "hi", "en"],
        "users": ["elders", "muslims", "workers"],
        "evidence": "https://www.drikpanchang.com/contribution/why-contribute-drik-panchang.html",
        "checked": "2026-12-19",
      },
  }
---

# Prayer and Ramzan timings

## When to use

- "aaj namaz ka time"
- "sehri iftar time Hyderabad"
- "Ramzan timetable"

## What you need

The city and country (India), the date (today if none), and the school or method the user follows (for example Hanafi for Asr). Ask if unsure.

## Steps

1. Read the Aladhan prayer times API docs at https://aladhan.com/prayer-times-api first, because the page does not confirm whether a key is needed; use only what the docs say.
2. Call the API with the city, country, method and school and read Fajr, Sunrise, Dhuhr, Asr, Maghrib and Isha.
3. For Ramzan, sehri ends at Fajr and iftar is at Maghrib; give both for each day asked.
4. Say that times differ slightly between mosques and calculation methods, and that the local mosque's timetable is the one to follow. For moon sighting and the start of Ramzan or Eid, defer to the local moon committee.
5. If the API fails or the docs show it needs a key the user lacks, ask the user for their mosque's printed timetable (photo or text) and read it instead.

## Privacy

Keep only the city name for a daily reminder if the user agrees.
Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.

## Reply

Answer in the user's language, short, key fact first.
Today's five times in a small list, with the method used. During Ramzan put sehri and iftar first.

## Sources

https://aladhan.com/prayer-times-api
https://www.drikpanchang.com/contribution/why-contribute-drik-panchang.html
