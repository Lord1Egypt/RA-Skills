---
name: in-fastag-toll-calc
description: Work out toll plazas and charges between two cities from the NHAI toll information page (toll calculator, toll kitna, route toll, Delhi Jaipur toll).
homepage: https://tis.nhai.gov.in/TollInformation.aspx
metadata:
  {
    "openclaw": { "emoji": "🧮", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["travellers", "truckers"],
        "evidence": "https://tis.nhai.gov.in/TollInformation.aspx",
        "checked": "2026-12-19",
      },
  }
---

# Toll cost on a route

## When to use

- "Delhi se Jaipur toll kitna"
- "toll for Pune to Goa"
- ""What is the car toll on the Mumbai to Pune expressway?""

## What you need

The start and end city, the vehicle class (car, LCV, bus, truck), and whether the trip is one way or return.

## Steps

1. Open https://tis.nhai.gov.in/TollInformation.aspx in the user's browser. This page was not confirmed as reachable when this skill was written, so say so if it fails.
2. Pick the national highway or plazas on the user's route and read each plaza's rate for the user's vehicle class and journey type. State expressways may not be on this page; say so.
3. Add the plaza charges and show each plaza with its amount.
4. Tell the user that rates change, so the total is an estimate to confirm on the page.
5. If the page needs a captcha, ask the user to solve it. If it is down or changed, give the link and ask the user to read the rates to you or send a screenshot.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

First line: total toll for the route and vehicle class. Then the plaza list and the caveat on rates.

## Sources

https://tis.nhai.gov.in/TollInformation.aspx
