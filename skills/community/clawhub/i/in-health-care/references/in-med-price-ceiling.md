---
name: in-med-price-ceiling
description: Check whether a medicine's price is above the NPPA ceiling price using the NPPA site or Pharma Sahi Daam app (NPPA, MRP, ceiling price, overcharging).
homepage: https://nppaindia.nic.in/
metadata:
  {
    "openclaw": { "emoji": "💰", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "health-care",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://nppaindia.nic.in/",
        "checked": "2026-12-19",
      },
  }
---

# Check medicine MRP ceiling

## When to use

- "dawai ka MRP zyada hai kya"
- "Is this medicine priced above the NPPA ceiling?"
- "Is tablet ka ceiling price kitna hai"

## What you need

The medicine name, strength, pack size and the MRP printed on the strip or bill. A photo of the strip works.

## Steps

1. Note the medicine name, strength, pack size and printed MRP from the user.
2. Open https://nppaindia.nic.in/ in the OpenClaw browser and look for the ceiling price or price list section. If the site does not load, say so, as it is sometimes slow, and ask the user to try the Pharma Sahi Daam app.
3. Search for the medicine. Read the ceiling price and its unit (per tablet or per pack), and compare with the printed MRP using the same unit.
4. If the medicine is not on the price-controlled list, say the ceiling does not apply; the MRP may still be legal.
5. If the MRP is above the ceiling, tell the user the page's own complaint route and to keep the strip and bill. Do not call it overcharging unless units and strengths match exactly.
6. If the portal is down or times out, say so, give the linked page and ask the user to try again later. If the page layout differs from these steps, describe what you see, do not guess field meanings, and ask the user.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Say 'above ceiling', 'within ceiling' or 'not price-controlled' first, with both numbers, then the next step.

## Sources

https://nppaindia.nic.in/
