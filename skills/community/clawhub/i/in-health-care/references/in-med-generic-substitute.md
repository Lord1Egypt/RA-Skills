---
name: in-med-generic-substitute
description: Find the Jan Aushadhi generic for a branded medicine on the PMBJP site, and confirm with the doctor (Jan Aushadhi, generic, sasta dawai).
homepage: https://janaushadhi.gov.in/
metadata:
  {
    "openclaw": { "emoji": "💊", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "health-care",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "poor families", "salaried"],
        "evidence": "https://organiser.org/2026/07/27/371959/bharat/from-300-to-20149-jan-aushadhi-kendras-how-pmbjp-is-transforming-affordable-healthcare-across-india/",
        "checked": "2026-12-19",
      },
  }
---

# Find cheaper generic

## When to use

- "is dawai ka sasta option batao"
- "Janaushadhi me kya milega"
- "Generic alternative for this medicine"

## What you need

The medicine name and strength from the prescription, as written. If the user sends a photo, read the name and confirm it back.

## Steps

1. Note the generic (salt) name and strength from the prescription or the strip. If you cannot tell the salt, ask the user to read the 'composition' line from the pack.
2. Open https://janaushadhi.gov.in/ in the OpenClaw browser and look for the product list or search. The site is JS-rendered; wait for the page to load. If the product list does not load or has no search, say so.
3. Search by the generic name. Read the product name, strength and price the page shows.
4. Tell the user the Jan Aushadhi product must match the same salt and strength, and that they should show the list to the doctor or pharmacist before switching.
5. If nothing is found, say it may not be sold under Jan Aushadhi and suggest the Kendra with `in-med-jan-aushadhi-store`.
6. If the portal is down or times out, say so, give the linked page and ask the user to try again later. If the page layout differs from these steps, describe what you see, do not guess field meanings, and ask the user.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Name the matching generic and price from the page, then say to confirm with the doctor or pharmacist before switching.

## Sources

https://janaushadhi.gov.in/
https://organiser.org/2026/07/27/371959/bharat/from-300-to-20149-jan-aushadhi-kendras-how-pmbjp-is-transforming-affordable-healthcare-across-india/
