---
name: in-akshaya-centre-locator
description: Help find the nearest Akshaya e-centre and what it offers (Akshaya kendram, Akshaya centre near me, e-District, Kerala)
homepage: https://akshaya.kerala.gov.in
metadata:
  {
    "openclaw": {"emoji": "📍"},
    "india":
      {
        "area": "state-kerala",
        "access": "document",
        "languages": ["ml", "en"],
        "users": ["elders", "rural"],
        "evidence": "https://www.deccanchronicle.com/nation/in-other-news/250516/e-district-kerala-hits-3-crore-transaction-mark.html",
        "checked": "2026-12-19",
      },
  }
---

# Find nearest Akshaya centre

## When to use

- "Ente aduthulla Akshaya kendram"
- "nearest Akshaya centre Kozhikode"
- "എന്റെ അടുത്തുള്ള അക്ഷയ കേന്ദ്രം എവിടെയാണ്?"

## What you need

The user's district and panchayat, municipality or town. If the user has a list or photo of nearby centres, ask them to send it.

## Steps

1. Ask for the district and local body if missing.
2. If the user sent a list, photo or message with centres, read it and pick the ones in their area: name, address, phone as printed.
3. Otherwise tell the user this skill has no verified centre list. The official site https://akshaya.kerala.gov.in did not respond when last checked, so open it with web_fetch only to see if it is back, and do not copy any centre from memory.
4. If the site loads and shows a centre list or locator, read the entries for the user's area and give the closest few.
5. If it does not load, say so and suggest asking the local panchayat or village office, or trying the linked page later.
6. For which services a centre offers, point to the e-District service list at https://edistrict.kerala.gov.in/generalService.htm?event=services and say the centre can confirm.

## Privacy

Do not keep personal details from the user's documents beyond this task. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: the nearest centre or a clear 'could not check the official list'. Then address and phone from the user's own document, then the next action.

## Sources

https://akshaya.kerala.gov.in
https://edistrict.kerala.gov.in/generalService.htm?event=services
