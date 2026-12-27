---
name: in-cancelled-diverted-trains
description: Check if your train is cancelled, diverted, rescheduled or short-terminated today on NTES (train cancelled, diverted, rescheduled, late)
homepage: https://enquiry.indianrail.gov.in/ntes/
metadata:
  {
    "openclaw": { "emoji": "🚧", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "trains",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone", "pilgrims"],
        "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=1703201",
        "checked": "2026-12-19",
      },
  }
---

# Is my train cancelled or diverted

## When to use

- "meri train cancel to nahi hui?"
- "Is train 12301 running today?"
- "Train late ya diverted to nahi, check karo"

## What you need

The train number or name and the date of journey (from the boarding station).

## Steps

1. Open https://enquiry.indianrail.gov.in/ntes/ in the OpenClaw browser. The page is public; no login is needed. NTES has no official open API, so read the page as a person would.
2. Open the cancelled, diverted or rescheduled trains list on that site (the menu labels may change; pick the ones with those words). Select the journey date.
3. Look for the train number. Read the status: fully cancelled, partly cancelled, diverted route, rescheduled with new time, or running.
4. If the page asks for a captcha, ask the user to solve it. If the page is down, say so and suggest the helpline on the linked official page; do not use third-party scrapers.
5. If the train is cancelled or diverted, offer `in-alternate-trains` and `in-cancel-ticket` for refund.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

The train number and date are not personal data. Do not store the user's PNR or name.

## Reply

First line: the train's status today in plain words, then the new time or route if any, then the next action.

## Sources

https://enquiry.indianrail.gov.in/ntes/
https://pib.gov.in/PressReleasePage.aspx?PRID=1703201
