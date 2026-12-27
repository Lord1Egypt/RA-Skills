---
name: in-tractor-custom-hiring
description: Find custom hiring centres and rental rates for tractors and harvesters near you (harvester kiraye par, CHC, farm machinery rent, kiraye)
homepage: https://farmmachinery.nic.in/
metadata:
  {
    "openclaw": { "emoji": "🚜", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "farming",
        "access": "browser_login",
        "languages": ["hi", "pa"],
        "users": ["farmers"],
        "evidence": "https://agrimachinery.nic.in/",
        "checked": "2026-12-19",
      },
  }
---

# Hire farm machinery nearby

## When to use

- "Harvester kiraye par kahan milega?"
- "Mere gaon ke paas tractor kiraye par milega?"
- "Where can I rent a combine harvester near Ludhiana?"
- The user sends a related document, photo or screenshot.

## What you need

The user's state and district, the machine, the dates, and the area to be worked.

## Steps

1. Open https://agrimachinery.nic.in/ and look for the custom hiring centre (CHC) page. The CHC portal at https://farmmachinery.nic.in/ did not load in our last check, so say it may be down.
2. Search by state and district, then read the centre name, machines and contact the page shows.
3. Give the rates only as the page shows them; if no rates appear, say to ask the centre.
4. If the portal fails, tell the user to ask the district agriculture office or the nearest Krishi Vigyan Kendra.
5. On a captcha or OTP, ask the user to type it.
6. Do not book or pay for the user; give the centre's contact for the user to call.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Keep only the crop, state and district if the user agrees to follow-up.

## Reply

Answer in the user's language, short.
First line: the key fact (status, amount, price or yes/no), then the next action.

## Sources

https://agrimachinery.nic.in/
https://farmmachinery.nic.in/
