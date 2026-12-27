---
name: in-ente-bhoomi-land-parcel
description: Look up Kerala digital resurvey land details, request a Land Parcel Map or thandaper copy and track it on Ente Bhoomi
homepage: https://entebhoomi.kerala.gov.in
metadata:
  {
    "openclaw": {"emoji": "🗺️", "requires": {"config": ["browser.enabled"]}},
    "india":
      {
        "area": "state-kerala",
        "access": "browser_login",
        "languages": ["ml", "en"],
        "users": ["farmers", "landowners", "nris"],
        "evidence": "https://entebhoomi.kerala.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Ente Bhoomi land parcel map, survey record and application tracking

## When to use

- "Ente bhoomiyude LPM engane edukkum?"
- "Check digital survey status of my village"
- "എന്റെ ഭൂമിയുടെ സർവേ വിവരങ്ങൾ നോക്കണം"

## What you need

District, taluk, village, survey number, and for own-land login the user's Aadhaar or mobile OTP, typed by the user.

## Steps

1. Open https://entebhoomi.kerala.gov.in in the OpenClaw browser.
2. For application tracking, use the tracking option; no login is needed. Enter the application number and read the status.
3. For land details or a Land Parcel Map, ask the user to log in themselves with Aadhaar or mobile OTP. Then choose district, taluk, village and survey number as the user gave them.
4. Read what the page shows: survey details, area, owner name as listed, and whether the village is in digital resurvey.
5. To request a copy, show the selected options and follow the Approval section before submitting. Any fee shown is paid by the user.
6. No API exists. If a record is missing or wrong, say so and suggest the village office or the resurvey help option on the site.
7. If the page shows a captcha or asks for an OTP, stop and ask the user to type it in the browser themselves or send it in chat for this one use. If the site is down, slow or its pages look different from these steps, tell the user, give the linked page, and suggest trying again later. Do not guess page names or fields.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the Aadhaar number or owner's full ID details; show the last four digits only. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: the land record found or the application status. Then the main details, then the next action.

## Sources

https://entebhoomi.kerala.gov.in
