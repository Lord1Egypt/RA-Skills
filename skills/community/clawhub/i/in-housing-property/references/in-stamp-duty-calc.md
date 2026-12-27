---
name: in-stamp-duty-calc
description: Work out stamp duty and registration fee for a sale, gift or release deed, with women's rebate by state (stamp duty, registry, registration charges)
homepage: https://igrsup.gov.in
metadata:
  {
    "openclaw": { "emoji": "🧮" },
    "india":
      {
        "area": "housing-property",
        "access": "document",
        "languages": ["en", "hi"],
        "users": ["buyers", "women"],
        "evidence": "https://igrsup.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Stamp duty and registration calculator

## When to use

- "20 lakh ka flat, UP mein stamp duty kitni, wife ke naam pe"
- "Stamp duty for a sale deed in Maharashtra"
- "Gift deed pe registration fee kitni lagegi?"

## What you need

The state, the deed type (sale, gift, release), the property value or circle rate, the property type and area, and who the buyer is (woman, man, joint). Ask for any missing item.

## Steps

1. Ask for any missing input.
2. There is no open API and rates change often. Get the current rate from the state's official page; for Uttar Pradesh see https://igrsup.gov.in. For another state, ask the user for the registration department's site and read the rate from there. Do not use rates from memory.
3. Take the higher of the deal value and the circle rate if the state rule says so; confirm this on the official page.
4. Apply the rate for the deed type and any rebate for women or joint buyers as stated on the page. Compute stamp duty and registration fee separately, then add them.
5. Show the working line by line and name the page and date the rates were read from.
6. Say the official calculator or the sub-registrar's office gives the final amount.

## Privacy

Do not keep property addresses, owner names or ID numbers after the reply.

## Reply

Reply in the user's language. First line: total stamp duty plus registration fee. Then the working and the source page.

## Sources

https://igrsup.gov.in
