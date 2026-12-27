---
name: in-pandal-hopping-route
description: Plan a Durga Puja or Ganesh pandal route with low-crowd times and safe transport (pandal hopping, Lalbaug, Kolkata puja).
homepage: https://project-osrm.org
metadata:
  {
    "openclaw": { "emoji": "🎪" },
    "india":
      {
        "area": "festivals-culture",
        "access": "public_page",
        "languages": ["bn", "mr", "en"],
        "users": ["families", "tourists"],
        "evidence": "https://trends.google.com/trends/explore?geo=IN&q=rangoli%20design",
        "checked": "2026-12-19",
      },
  }
---

# Pandal hopping route and crowd time

## When to use

- "Kolkata Durga puja pandal route"
- "Lalbaug visit kab jaaun"

## What you need

The city, the pandals the user wants, the date and time window, group (kids, elders), and how they travel. Ask them to send the pandal list or address if they have one.

## Steps

1. Make a list of pandals with addresses from what the user gave; do not invent a pandal's address, ask the user or tell them to check the organiser's page.
2. Order them into a short loop with OSRM (https://project-osrm.org; the public demo server is rate-limited, so make few requests) or Google Maps Directions (https://developers.google.com/maps; needs the user's key and billing), then read the distance and time.
3. Advise low-crowd times in general terms: early morning and weekday daytime are usually quieter, and the last evenings are the busiest; say crowd timing is a guess unless the user shares live information.
4. Suggest safe transport: metro or local train where it runs, shared cabs from official stands, walk the last stretch, keep a meeting point for groups, and expect road closures near pandals that you cannot confirm.
5. If a routing service fails, give an order based on neighbourhoods and tell the user to check the map app.

## Privacy

Do not keep the user's live location or home address.
Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.

## Reply

Answer in the user's language, short, key fact first.
A numbered route: pandal, rough time to spend, travel time to the next, then two tips on crowd and safety.

## Sources

https://project-osrm.org
https://developers.google.com/maps
https://trends.google.com/trends/explore?geo=IN&q=rangoli%20design
