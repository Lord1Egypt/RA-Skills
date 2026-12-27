---
name: in-civic-drain-sewage
description: File a sewage, blocked drain or stagnant water complaint with your city (naali jam, sewer overflow, Swachhata app)
homepage: https://sbmurban.org/swachhtha-app
metadata:
  {
    "openclaw": { "emoji": "🚰", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "civic-complaints",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["slum", "urban"],
        "evidence": "https://sbmurban.org/swachhtha-app",
        "checked": "2026-12-19",
      },
  }
---

# Sewage and drain overflow complaint

## When to use

- "Naali jam hai, complaint kar do"
- "Sewer overflow ho raha hai gali me"
- "Blocked drain near my house, report it"

## What you need

City, area and landmark, what is overflowing or blocked, how long, and a photo if possible.
The user's login on the city app or portal.

## Steps

1. Ask for the exact place (street, ward or landmark) and the city, then what is wrong in one line: drain, sewer or stagnant water.
2. Find the city's official complaint route. Use the Swachhata app described at https://sbmurban.org/swachhtha-app, or the city's own app or portal. There is no common API, so ask the user which one they use.
3. Ask the user to send a clear photo if one helps. Do not invent a ward or officer name; use only what the portal shows.
4. In the browser, with the user logged in, fill the category, location and description from the user's words.
5. Show the filled complaint and wait for approval before submitting.
6. Save the complaint number the page gives. Offer to re-check the status after a few days.
7. If a captcha or OTP appears, stop and ask the user to type it themselves. If the page is down, has changed, or a field is missing, say so, give the link, and ask the user to check the official page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: the key fact (what is filed, the status, or what to do first).
Then the reference number or next action, for example "Want me to check the status later?".

## Sources

https://sbmurban.org/swachhtha-app
