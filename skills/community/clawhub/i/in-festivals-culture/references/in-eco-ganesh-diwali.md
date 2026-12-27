---
name: in-eco-ganesh-diwali
description: Give local firecracker and immersion rules, air quality warning and safe celebration tips (green crackers, Ganesh visarjan, Diwali patakhe).
homepage: https://cpcb.nic.in
metadata:
  {
    "openclaw": { "emoji": "🌱" },
    "india":
      {
        "area": "festivals-culture",
        "access": "public_page",
        "languages": ["hi", "en"],
        "users": ["families", "parents", "urban residents"],
        "evidence": "https://trends.google.com/trends/explore?geo=IN&q=rangoli%20design",
        "checked": "2026-12-19",
      },
  }
---

# Eco-friendly and safe festival tips

## When to use

- "Delhi mein patakhe allowed hain?"
- "Ganesh visarjan rules Mumbai"
- "green crackers kya hain"

## What you need

The city or state, the festival and the date. Ask the city if missing, since rules differ by place and year.

## Steps

1. Rules: check the national pollution board page https://cpcb.nic.in and the state pollution control board page of the user's state, plus any recent court or municipal order the user mentions. Never state a ban or a time window from memory; say what the page shows and its date.
2. If you find no clear current rule, say so and tell the user to check the notice from the state board or the city municipal body.
3. Air quality: fetch the city's forecast from the Open-Meteo air quality API, https://open-meteo.com/en/docs/air-quality-api (free for non-commercial use, no key), using the city's latitude and longitude. Read the European or US AQI value. CPCB's AQI page https://app.cpcbccr.com/AQI_India/ has no formal API.
4. Give the AQI band: if high, advise children, elders and people with asthma to stay indoors, and to avoid crackers.
5. Give safe-celebration tips: green crackers only where allowed, keep water and sand nearby, keep children away, use eco-friendly clay idols and artificial tanks for immersion, and avoid plaster of Paris and chemical colours.
6. If a page is down or changed, say so and link it.

## Privacy

Nothing personal is needed beyond the city. Do not keep it after the chat.

## Reply

Reply in the user's language. First line: whether crackers or immersion are allowed in the city per the page, with its date, or "I could not confirm, please check".
Then the AQI and three safety tips.

## Sources

https://cpcb.nic.in
https://open-meteo.com/en/docs/air-quality-api
https://app.cpcbccr.com/AQI_India/
