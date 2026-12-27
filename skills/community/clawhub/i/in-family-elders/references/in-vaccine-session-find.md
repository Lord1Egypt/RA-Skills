---
name: in-vaccine-session-find
description: Find the next anganwadi or health centre vaccination day near the user using the U-WIN session finder (Mamta Diwas, immunisation day, ASHA).
homepage: https://uwin.mohfw.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "📍",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "family-elders",
      "access": "browser_login",
      "languages": [
        "hi",
        "bn",
        "or"
      ],
      "users": [
        "parents",
        "rural",
        "women"
      ],
      "evidence": "https://theprint.in/india/14-8-crore-pregnant-women-children-registered-on-u-win-portal-till-feb-3-nadda/2850986",
      "checked": "2026-12-19"
    }
  }
---

# Nearest vaccination session

## When to use

- "Mamta diwas kab hai"
- "Teekakaran kobe hobe amader gaon e" (Bengali)
- "Where is the next vaccination session near me?"

## What you need

The user's state, district and village or ward, and the child's age. The user types any OTP or captcha.

## Steps

1. Open https://uwin.mohfw.gov.in/ in the OpenClaw browser and look for a session or vaccination centre search. There is no public API, so only use what the page shows.
2. Enter the state, district and area the user gave. If a captcha or OTP appears, stop and ask the user to type it; never guess it.
3. Read the session dates, place and time shown.
4. If the page shows no session or needs a login the user does not have, tell them to ask the local ASHA worker or anganwadi worker for the next session day and place.
5. If the site is down, slow or looks different from these steps, tell the user, give the link, and suggest trying later; do not guess at fields.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language. First line: the next session date and place. If none is found, say who to ask.

## Sources

https://uwin.mohfw.gov.in/
https://theprint.in/india/14-8-crore-pregnant-women-children-registered-on-u-win-portal-till-feb-3-nadda/2850986
