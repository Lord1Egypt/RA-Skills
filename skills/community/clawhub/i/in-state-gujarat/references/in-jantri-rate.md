---
name: in-jantri-rate
description: Look up the Gujarat jantri guideline rate per sq m for a locality on GARVI and estimate stamp duty (jantri rate, circle rate, stamp duty).
homepage: https://garvi.gujarat.gov.in
metadata:
  {
    "openclaw": { "emoji": "🏠", "requires": { "config": ["browser.enabled"] }, },
    "india":
      {
        "area": "state-gujarat",
        "access": "browser_login",
        "languages": ["gu", "hi", "en"],
        "users": ["buyers", "sellers", "shopkeepers"],
        "evidence": "https://garvi.gujarat.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Look up jantri rate

## When to use

- "jantri rate Satellite Ahmedabad"
- "jantri ketli che?"
- "Gujarat mein is zone ka jantri rate kya hai?"

## What you need

District, taluka, village or locality, zone and the property type. The sale price if the user wants stamp duty.

## Steps

1. Open the OpenClaw browser and go to https://garvi.gujarat.gov.in.
2. Find the jantri rate lookup. Choose district, taluka, village or area and zone.
3. Read the rate per sq m for the property type the page shows.
4. For stamp duty, read the current stamp duty rule from the GARVI pages or the linked official notice. If you cannot find it, give only the jantri rate and say stamp duty must be checked there.
5. State that the result is an estimate and the registration office's calculation is final.
6. If the site shows a captcha or asks for an OTP, stop and ask the user to type it in the browser themselves, or send it in chat for this one use.
7. If the site is down, times out or looks different from these steps, say so, give the official link and ask the user to try again later or check the page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep property owner names or survey numbers.

## Reply

Reply in the user's language (Gujarati, Hindi or English), short.
Put the key fact first, then the next action.

## Sources

https://garvi.gujarat.gov.in
