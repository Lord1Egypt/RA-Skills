---
name: in-irrigation-schedule
description: Suggest when to irrigate from crop stage, soil and rain forecast using evapotranspiration (paani kab dena hai, sinchai, irrigation).
homepage: https://open-meteo.com/
metadata:
  {
    "openclaw": { "emoji": "💧" },
    "india":
      {
        "area": "farming",
        "access": "public_page",
        "languages": ["hi"],
        "users": ["farmers"],
        "evidence": "https://mausam.imd.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Irrigation planner

## When to use

- "paani kab dena hai"
- "Should I irrigate my wheat tomorrow or wait for rain?"
- "Sinchai ka schedule banao gehu ke liye"

## What you need

The crop and its stage or sowing date, soil type, irrigation method, and the village or district.

## Steps

1. Fetch the forecast and reference evapotranspiration for the place from Open-Meteo (https://open-meteo.com/); read its documentation there for the request format.
2. Use the rain forecast from the next 3 days. Cross-check warnings at https://mausam.imd.gov.in/.
3. Take the crop stage from the crop calendar (see in-crop-calendar) and work out the water need roughly: crop water use is about reference evapotranspiration times the stage factor from the source you name.
4. If at least 10 mm of rain is likely in two days, advise waiting; otherwise advise irrigating in the cooler part of the day. Give the reason.
5. Say this is a rough guide and to check field moisture by hand.
6. If a service is down, say so and fall back to a general rule from the crop calendar.

## Privacy

Keep only place, crop and sowing date for this chat.

## Reply

Answer in the user's language. First line: irrigate today, wait, or irrigate on a named day. Then the reason.

## Sources

https://open-meteo.com/
https://mausam.imd.gov.in/
