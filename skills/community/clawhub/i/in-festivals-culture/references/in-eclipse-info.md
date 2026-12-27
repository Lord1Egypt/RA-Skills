---
name: in-eclipse-info
description: Say whether a solar or lunar eclipse is visible from your city, with sutak start and end and dos and don'ts (grahan, chandra grahan, surya grahan).
homepage: https://eclipse.gsfc.nasa.gov/
metadata:
  {
    "openclaw": { "emoji": "🌘" },
    "india":
      {
        "area": "festivals-culture",
        "access": "public_page",
        "languages": ["hi", "en"],
        "users": ["elders", "students", "women"],
        "evidence": "https://www.drikpanchang.com/contribution/why-contribute-drik-panchang.html",
        "checked": "2026-12-19",
      },
  }
---

# Eclipse timing and sutak

## When to use

- "chandra grahan aaj kitne baje"
- "sutak kab shuru hoga"
- "eclipse visible in Hyderabad"

## What you need

The city, and the date or "the next eclipse". Ask the city if missing: visibility and timings depend on it.

## Steps

1. Read the eclipse tables at https://eclipse.gsfc.nasa.gov/ with web_fetch to find the eclipse date, type (total, partial, penumbral) and the global visibility. Prefer the lists for the year the user asks about.
2. To get local times, compute with the open ephemeris tool if one is set up (Swiss Ephemeris via pyswisseph, or the open-source drik-panchanga code at https://github.com/webresh/drik-panchanga). Pass only validated date, time and city values to any command, never raw user text. If you cannot compute them, give only the NASA global facts and say the local times need a local source.
3. Visible means the Moon or Sun is above the horizon of the city during the eclipse. If it is not visible in India or in the city, say so; many traditions skip the sutak then.
4. Sutak: tradition counts 12 hours before a solar eclipse and 9 hours before a lunar eclipse until its end. State this as tradition, not science, and say customs differ by community.
5. Safety: never look at the Sun without certified eclipse glasses. Lunar eclipses are safe to watch. No medical claims about pregnancy or food; say the user can ask their doctor.
6. If the NASA page is down or changed, say so and ask the user to check the page.

## Privacy

Nothing personal is needed beyond the city. Do not keep it after the chat.

## Reply

Reply in the user's language. First line: visible or not in the city, the eclipse type and date.
Then the start, maximum and end times, the sutak window, and one safety line.

## Sources

https://eclipse.gsfc.nasa.gov/
