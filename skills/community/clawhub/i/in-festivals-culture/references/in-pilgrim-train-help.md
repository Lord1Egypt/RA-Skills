---
name: in-pilgrim-train-help
description: Check special festival and pilgrimage trains and plan booking dates before the rush (Chhath special, Holi special, IRCTC, NTES).
homepage: https://www.irctc.co.in
metadata:
  {
    "openclaw": { "emoji": "🚉", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "festivals-culture",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["families", "migrants", "workers"],
        "evidence": "https://www.business-standard.com/india-news/over-3-3-million-users-from-183-countries-visit-maha-kumbh-website-up-govt-125010601056_1.html",
        "checked": "2026-12-19",
      },
  }
---

# Special trains for festivals

## When to use

- "Chhath special train Delhi Patna"
- "Holi special trains list"
- "Chhath ke liye special train kaun si hai"

## What you need

The route (from and to), travel date, class and number of passengers. Needs the OpenClaw browser enabled; for booking the user logs in to IRCTC themselves.

## Steps

1. Search the Indian Railways press release notices for the festival and note train number, name, route, dates and stops; if you cannot find a notice, say none was found and do not guess.
2. Check each train on NTES at https://enquiry.indianrail.gov.in (HTML pages, read only) for the running days and timings.
3. Open https://www.irctc.co.in in the browser for availability. IRCTC has no open API; the user logs in themselves and you only read availability and fares shown.
4. Advise to book as early as the booking window allows; do not state the window length, tell the user to check IRCTC. For waitlisted tickets suggest `in-pnr-status` and alternatives such as another date or nearby station.
5. On a captcha, OTP or login screen, hand control to the user. If a page is down or looks changed, say so and give the link.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep IRCTC login, passenger names or ID numbers.
Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.

## Reply

Answer in the user's language, short, key fact first.
List special trains with number, days, departure and arrival. Then the booking advice and what to do if waitlisted.

## Sources

https://www.irctc.co.in
https://enquiry.indianrail.gov.in
https://www.business-standard.com/india-news/over-3-3-million-users-from-183-countries-visit-maha-kumbh-website-up-govt-125010601056_1.html
