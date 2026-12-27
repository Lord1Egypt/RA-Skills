---
name: in-crop-recommendation
description: Suggest crops and varieties for soil, season, water and district from KVK and soil health card data (kya bona, rabi, kharif, SHC).
homepage: https://kvk.icar.gov.in
metadata:
  {
    "openclaw": { "emoji": "🌾" },
    "india":
      {
        "area": "farming",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["farmers"],
        "evidence": "https://www.newsonair.gov.in/over-25-crore-soil-health-cards-distributed-to-farmers-across-country-says-govt",
        "checked": "2026-12-19",
      },
  }
---

# Which crop suits my soil and season

## When to use

- "is baar rabi mein kya bona chahiye"
- "Which crop suits my black soil with limited water?"
- The user sends a soil health card and asks what to grow.

## What you need

The district and state, season, soil type or soil health card, water source (rain, borewell, canal), and what was grown last season.

## Steps

1. If the user sent a soil health card, read pH, organic carbon and the nutrient ratings. Do not guess missing values.
2. Open https://kvk.icar.gov.in and find the Krishi Vigyan Kendra for the user's district; read its recommended crops and varieties for the season if published.
3. Match the options to water and soil: say which crops need more irrigation and which are tolerant of drought or salinity, from the KVK page.
4. Give two or three options with the reason for each. Say final choice should be confirmed with the KVK or the district agriculture office.
5. If the KVK page is down, changed or has nothing for the district, say so and give the link. Do not name varieties you cannot find on an official page.

## Privacy

If a soil health card is sent, do not keep its farmer ID or the farmer's Aadhaar. Keep only the nutrient values for this chat.

## Reply

Answer in the user's language. First line: the best one or two crops for this season. Then reasons in short points and the KVK link to confirm.

## Sources

https://kvk.icar.gov.in
https://www.newsonair.gov.in/over-25-crore-soil-health-cards-distributed-to-farmers-across-country-says-govt
