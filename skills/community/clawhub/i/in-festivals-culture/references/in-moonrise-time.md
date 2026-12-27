---
name: in-moonrise-time
description: Give city-wise moonrise time for Karva Chauth, Sankashti and Eid moon-sighting night (chand kab niklega, chandrodaya, moonrise).
homepage: https://www.drikpanchang.com/contribution/why-contribute-drik-panchang.html
metadata:
  {
    "openclaw": { "emoji": "🌙" },
    "india":
      {
        "area": "festivals-culture",
        "access": "public_page",
        "languages": ["hi", "ur", "en"],
        "users": ["elders", "muslims", "women"],
        "evidence": "https://www.drikpanchang.com/contribution/why-contribute-drik-panchang.html",
        "checked": "2026-12-19",
      },
  }
---

# Moonrise time for Karva Chauth, Sankashti, Eid

## When to use

- "karva chauth moonrise Delhi"
- "chand kab niklega aaj"
- "Eid moon sighting time"

## What you need

The city or latitude and longitude, and the date. For a vrat, the name of the vrat.

## Steps

1. Get the city's latitude, longitude and time zone (Asia/Kolkata for India).
2. Compute moonrise for that date and place locally with Skyfield or Swiss Ephemeris. Open-Meteo has no moonrise, so do not look for it there.
3. State the result as a time in IST with a note that it is an astronomical estimate; local hills, haze and the vrat's own rules can shift when the moon is actually seen, so tell the user to confirm with the local mosque, committee or temple.
4. For Karva Chauth or Sankashti, give the moonrise time on the vrat date. Name the tithi only if you computed it; otherwise tell the user to check the vrat date in a panchang.
5. For Eid or Ramzan, say that the start depends on the actual moon sighting announced by the local moon committee, and that a computed time only tells when sighting is possible; do not announce Eid.

## Privacy

Keep only the city name if the user wants a reminder.
Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.

## Reply

Answer in the user's language, short, key fact first.
First line: moonrise time in the city on the date. Then a one-line caution to confirm with the local authority.

## Sources

https://www.drikpanchang.com/contribution/why-contribute-drik-panchang.html
