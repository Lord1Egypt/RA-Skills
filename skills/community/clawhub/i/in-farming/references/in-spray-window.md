---
name: in-spray-window
description: Tell whether wind and rain allow spraying pesticide today from Open-Meteo hourly forecast (aaj dawai chhidak sakte hain, spray, mausam, kisan)
homepage: https://open-meteo.com/
metadata:
  {
    "openclaw": { "emoji": "🌤️" },
    "india":
      {
        "area": "farming",
        "access": "public_page",
        "languages": ["hi", "mr"],
        "users": ["farmers"],
        "evidence": "https://mausam.imd.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Safe spraying window

## When to use

- "Aaj dawai chhidak sakte hain?"
- "Kal subah spray karna theek rahega?"
- "Is it safe to spray pesticide this afternoon?"
- The user sends a related document, photo or screenshot.

## What you need

The village or town and state, or the user's shared location, and the day or hours they want to spray.

## Steps

1. Find the place's latitude and longitude from the open geocoding on https://open-meteo.com/ ; if you cannot confirm the place, ask the user to name the nearest town.
2. Use `web_fetch` on the Open-Meteo forecast with hourly wind speed, precipitation and precipitation probability. Never build a shell command from user text.
3. For each hour, mark it good if wind is light and no rain is expected in that hour or the next few; say wind and rain are the reasons.
4. Suggest the best one or two windows. The product label and local agriculture advice decide the safe limits, so tell the user to follow the label.
5. If Open-Meteo is down, tell the user and point to https://mausam.imd.gov.in/ for the local forecast.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Keep only the crop, state and district if the user agrees to follow-up.

## Reply

Answer in the user's language, short.
First line: the key fact (status, amount, price or yes/no), then the next action.

## Sources

https://open-meteo.com/
https://mausam.imd.gov.in/
