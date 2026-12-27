---
name: in-civic-pothole
description: Report a pothole or damaged road with photo and location to the city body (gaddha, road complaint, BBMP Sahaaya, MCD 311)
homepage: https://sahaaya.bbmp.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🕳️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "civic-complaints",
        "access": "browser_login",
        "languages": ["hi", "en", "kn"],
        "users": ["commuters", "urban"],
        "evidence": "https://sbmurban.org/swachhtha-app",
        "checked": "2026-12-19",
      },
  }
---

# Report potholes and road damage

## When to use

- "Gaddhe ki photo hai, complaint kar do"
- "Pothole near my house, report it"
- "ಹೊಂಡದ ಬಗ್ಗೆ ದೂರು ನೀಡಬೇಕು"

## What you need

A photo of the damage, the street and landmark or a map pin, and the city.
The user's login on the city app or portal.

## Steps

1. Ask for the exact place (street, ward or landmark) and the city, then what is wrong in one line: pothole or road damage.
2. Find the city's official complaint route. Use the city's own app or portal: Bengaluru BBMP Sahaaya https://sahaaya.bbmp.gov.in/, or the MCD 311 app, GHMC or PMC portals the user names. There is no common API.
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

https://sahaaya.bbmp.gov.in/
https://sbmurban.org/swachhtha-app
