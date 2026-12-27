---
name: in-special-trains
description: List announced special trains on a route from railway and PIB press releases (special train, festival special, Holi, Diwali, summer special).
homepage: https://indianrailways.gov.in
metadata:
  {
    "openclaw": { "emoji": "🚆", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "trains",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["families", "migrant-workers"],
        "evidence": "https://www.business-standard.com/india-news/diwali-rush-irctc-website-crashes-before-tatkal-bookings-users-frustrated-125101700604_1.html",
        "checked": "2026-12-19",
      },
  }
---

# Special trains on a route

## When to use

- "Holi special train Delhi Patna"
- "Is there a Diwali special from Mumbai to Lucknow?"
- "Chhath ke liye special train hai kya?"

## What you need

The route (from, to), the approximate travel date, and the festival if any.

## Steps

1. Open https://indianrailways.gov.in and look for press releases or notices of the relevant zonal railway for the route. Also search https://pib.gov.in for the Ministry of Railways release.
2. Read train number, name, origin, destination, dates of run, stops and classes from the notice.
3. Check the running days and booking opening with the notice itself; do not state a booking date unless the notice does.
4. To check seats, offer the `in-seat-availability` skill using the train number.
5. If no notice is found, say none is announced yet and to check the links again later. If a captcha appears, show it to the user and ask them to type the answer or send it in chat; never try to bypass it. If the page is down, times out or has changed so the fields are not where this skill says, say so, do not guess, and give the link so the user can check it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.
Do not keep passwords, OTPs or captcha answers.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. List trains with number, dates and stops, then how to book.

## Sources

https://indianrailways.gov.in
https://pib.gov.in
https://www.business-standard.com/india-news/diwali-rush-irctc-website-crashes-before-tatkal-bookings-users-frustrated-125101700604_1.html
