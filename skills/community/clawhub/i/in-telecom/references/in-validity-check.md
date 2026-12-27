---
name: in-validity-check
description: Check remaining data, balance and plan validity of an Indian mobile number using USSD codes or the operator app (data balance, validity, *121#, *123#).
homepage: https://telecomlead.com/4g-lte/indias-wireless-subscriber-base-rises-to-1-17-bn-in-november-2025-trai-data-shows-123984
metadata:
  {
    "openclaw": { "emoji": "📶", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "telecom",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://telecomlead.com/4g-lte/indias-wireless-subscriber-base-rises-to-1-17-bn-in-november-2025-trai-data-shows-123984",
        "checked": "2026-12-19",
      },
  }
---

# Check balance and plan validity

## When to use

- "mera data kitna bacha hai"
- "Plan kab khatam hoga?"
- "When does my plan end?"
- "Meri validity kitni bachi hai"

## What you need

The user's operator (Jio, Airtel, Vi, BSNL or other).
For the app route, the user's own logged-in operator app or site in the OpenClaw browser.
Never ask for the login password.

## Steps

1. Ask which operator the SIM is from.
2. Give the USSD route first, since it needs no login.
   Tell the user to dial one of these codes themselves from the phone dialler: *121#, *123# or *199#.
   Which code works differs by operator and circle, and these codes are unverified, so say "try one; if it fails, use the app".
   You cannot dial for the user.
3. If the user sends a screenshot or SMS of the result, read it and report: balance, data left, validity date and any pack name.
4. For the app route, open the operator's own site or app in the OpenClaw browser on the user's machine, only when the user is already signed in or signs in themselves.
   Read the home or plan details page: balance, data left and expiry date.
5. If the page asks for an OTP or captcha, stop and ask the user to enter it.
   If the site is down or the page has changed, say so and fall back to USSD or the operator's app.
6. Do not recharge, change a plan or start any service from this skill.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the mobile number, OTPs or session cookies.
Show the number back only as the last four digits.

## Reply

Answer in the user's language.
First line: data left, balance and the validity end date.
Then the next action, for example "Your plan ends in 2 days, want me to look at cheaper plans?".

## Sources

https://telecomlead.com/4g-lte/indias-wireless-subscriber-base-rises-to-1-17-bn-in-november-2025-trai-data-shows-123984
