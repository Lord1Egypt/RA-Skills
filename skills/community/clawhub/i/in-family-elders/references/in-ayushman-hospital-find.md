---
name: in-ayushman-hospital-find
description: Find Ayushman Bharat PMJAY empanelled hospitals near you for a given specialty (Ayushman hospital list, PMJAY hospital, cashless hospital)
homepage: https://hospitals.pmjay.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "🔎",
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
        "en"
      ],
      "users": [
        "elders",
        "poor-families"
      ],
      "evidence": "https://www.outlookmoney.com/news/around-70-of-elderly-in-india-are-financially-dependent-many-work-after-retirement-to-survive-report",
      "checked": "2026-12-19"
    }
  }
---

# Find Ayushman-empanelled hospital

## When to use

- "Ayushman wala hospital paas mein"
- "Find an Ayushman hospital for heart treatment in Pune."

## What you need

The user's state and district or city, and the specialty or treatment needed.

## Steps

1. Open https://hospitals.pmjay.gov.in/ in the OpenClaw browser. It could not be checked when this skill was written, so say so if it does not load.
2. Select the state, district and specialty the user gave. Read the list of hospitals: name, address, and the phone if shown.
3. Give the three or four nearest and say to call first to confirm the hospital still takes Ayushman cards for that treatment.
4. If the search has a captcha, ask the user to type it. If the site is down or changed, say so and suggest helpline 14555 or the Ayushman app.
5. If the site is down, shows an error or no longer matches these steps, stop, tell the user, and point them to the linked official page to try later or ask at a help desk.
6. If a captcha or OTP appears, ask the user to type it themselves; do not guess or bypass it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep health details after the reply.

## Reply

Reply in the user's language, short, with the key fact first, then the next action.

## Sources

https://hospitals.pmjay.gov.in/
