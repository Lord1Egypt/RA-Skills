---
name: in-coach-position
description: Show where a coach (S5, B2, A1) stops on the platform and the train's coach order on NTES (coach position, coach composition, where to stand)
homepage: https://enquiry.indianrail.gov.in/ntes/
metadata:
  {
    "openclaw": { "emoji": "🚃", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "trains",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "first-time travellers", "women"],
        "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=1703201",
        "checked": "2026-12-19",
      },
  }
---

# Find your coach position

## When to use

- "S7 coach kahan lagega?"
- "Where will B2 stop on the platform?"
- "Train me coach ka order batao, bujurg sath me hain"

## What you need

The train number and the user's coach (from the ticket). If missing, ask for the ticket or PNR.

## Steps

1. Open https://enquiry.indianrail.gov.in/ntes/ in the OpenClaw browser. No login is needed. NTES has no official open API; read the page as a person would.
2. Open the coach composition or coach position option and enter the train number. If the menu has changed, pick the option with coach in its label.
3. Read the order of coaches from the engine end. Find the user's coach and say which coaches are before and after it, and whether it is near the front, middle or rear.
4. Say that coach order can change on the day and that the station board and the coach indicator are the final check; many stations show coach position boards.
5. If a captcha appears, ask the user to solve it. If the page does not show the train, say so and tell the user to look at the board on the platform.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

The train number is not personal data. Do not store the user's PNR or seat.

## Reply

First line: coach and its place in the train (for example, 5th from the engine). Then where to wait on the platform and a note to check the board.

## Sources

https://enquiry.indianrail.gov.in/ntes/
https://pib.gov.in/PressReleasePage.aspx?PRID=1703201
