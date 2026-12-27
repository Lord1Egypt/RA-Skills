---
name: in-fancy-number-booking
description: Check fancy vehicle registration number availability and auction on Vahan Parivahan (Kerala RTO, fancy number, choice number)
homepage: https://vahan.parivahan.gov.in
metadata:
  {
    "openclaw": {"emoji": "🔢", "requires": {"config": ["browser.enabled"]}},
    "india":
      {
        "area": "state-kerala",
        "access": "browser_login",
        "languages": ["ml", "en"],
        "users": ["vehicle owners"],
        "evidence": "https://www.onmanorama.com/news/kerala/2020/06/26/kerala-seeks-to-plug-loopholes-in-vehicle-registration-portal.html",
        "checked": "2026-12-19",
      },
  }
---

# Fancy registration number auction

## When to use

- "Fancy number venam"
- "ഫാൻസി നമ്പർ വേണം"

## What you need

The preferred number or pattern, the vehicle details, the RTO or series, and the user's own login.

## Steps

1. Open https://vahan.parivahan.gov.in in the OpenClaw browser and go to the fancy number module for Kerala.
2. The user logs in or types any OTP themselves.
3. Enter the number or series the user wants and read whether it is available, or open for auction, and the dates shown.
4. If an auction is open, read the base fee, closing time and rules from the page. Do not quote any fee from memory.
5. Placing a bid or paying is an action: show the number, amount and vehicle, and follow the Approval section. Never place a bid that the user has not named.
6. Suggest a few alternatives only from numbers the page lists as available.
7. If the page shows a captcha or asks for an OTP, stop and ask the user to type it in the browser themselves or send it in chat for this one use. If the site is down, slow or its pages look different from these steps, tell the user, give the linked page, and suggest trying again later. Do not guess page names or fields.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep vehicle registration or chassis numbers after the task. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: the number and whether it is available or in auction. Then the dates and amounts from the page, then the next action.

## Sources

https://vahan.parivahan.gov.in
