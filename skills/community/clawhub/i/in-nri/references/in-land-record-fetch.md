---
name: in-land-record-fetch
description: Fetch a state land record (7/12, khasra, khatauni) for a survey number and summarise owner and mutation (7/12 utara, Bhulekh, ROR)
homepage: https://anyror.gujarat.gov.in
metadata:
  {
    "openclaw": { "emoji": "🌾", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "nri",
        "access": "browser_login",
        "languages": ["hi", "mr", "te", "kn", "gu"],
        "users": ["farmers", "nris", "owners"],
        "evidence": "https://gulfnews.com/going-out/society/property-grab-nightmare-for-indian-expats-1.1133525",
        "checked": "2026-12-19",
      },
  }
---

# Land record (khasra/7-12) fetch

## When to use

- "Show 7/12 extract for my Pune land"
- "Khasra khatauni nikalo"
- "Maza satbara utara dakhva"

## What you need

State, district, taluka or tehsil, village, and the survey, khasra or gat number. Ask for any missing item. The user logs in or solves captchas on the state portal themselves.

## Steps

1. Find the right state portal. The Gujarat portal https://anyror.gujarat.gov.in was reachable when checked. For other states (UP, Maharashtra and others) the portals did not respond in the last check and there is no open API, so tell the user to open their state's official land record site and share what it shows.
2. Open the portal in the OpenClaw browser, choose the record type (7/12, village form, khasra or khatauni), then district, taluka and village from the dropdowns.
3. Enter the survey or khasra number. If a captcha appears, ask the user to type it. If an OTP is needed, ask the user to enter it.
4. Read the result: owner names, area, land type, mutation entries (number, date, reason) and any loan or encumbrance note. If the user sends a PDF or screenshot of the record instead, read that.
5. If the portal is down, in a different language, or the layout changed, say so and ask the user to send a screenshot. Do not guess field names.
6. The online extract is for information. Say that a certified copy from the local revenue office is needed for legal use, and to check the state portal for how to get one.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep owner names, survey numbers with village, or ID numbers beyond this chat unless the user asks.

## Reply

Reply in the user's language, short.
First line: the key fact (status, amount, answer or next deadline shown on the official page).
Then the next action for the user, and the official link to check.

## Sources

https://anyror.gujarat.gov.in
