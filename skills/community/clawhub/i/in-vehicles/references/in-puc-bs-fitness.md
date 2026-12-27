---
name: in-puc-bs-fitness
description: Check if a petrol or diesel vehicle is allowed in Delhi-NCR by age and fuel, using Vahan details (Delhi old vehicle ban, 10 year diesel, 15 year petrol).
homepage: https://vahan.parivahan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🏙️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["ncr-owners"],
        "evidence": "https://thesecretariat.in/article/rising-e-challans-a-concern-for-transporters",
        "checked": "2026-12-19",
      },
  }
---

# Delhi old-vehicle ban check

## When to use

- "meri diesel gaadi Delhi me chalegi"
- ""Meri diesel gaadi Delhi me chalegi?""

## What you need

The vehicle number or the RC (registration date, fuel type). The user logs in to Vahan.

## Steps

1. Get the registration date and fuel from the RC copy or from the Vahan vehicle search at https://vahan.parivahan.gov.in.
2. Read the current rule from the official Delhi transport page https://transport.delhi.gov.in, as age limits and enforcement change. Do not rely on memory.
3. Compare the vehicle's age and fuel with the rule and say clearly if the vehicle is allowed, at risk, or not allowed.
4. If it is not allowed, explain the options the page lists and tell the user to check with the Delhi transport department; do not give legal advice.
5. If a captcha or OTP appears, stop and ask the user to type it themselves or send it in chat for this one use.
6. If the page is down or has changed, say so, do not guess, and give the official link for the user to open.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the vehicle number. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

First line: allowed or not, with the rule and the source. Then the next action.

## Sources

https://vahan.parivahan.gov.in
https://transport.delhi.gov.in
