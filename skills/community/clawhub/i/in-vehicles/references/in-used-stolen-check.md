---
name: in-used-stolen-check
description: Check if a used vehicle may be stolen using Vahan and state police portals (stolen vehicle check, chori gaadi, FIR check)
homepage: https://vahan.parivahan.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🚨", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["buyers"],
        "evidence": "https://www.businesstoday.in/latest/economy/story/red-fort-blast-puts-spotlight-on-rc-transfer-delays-used-car-market-has-outgrown-regulation-say-dealers-502211-2025-11-14",
        "checked": "2026-12-19",
      },
  }
---

# Stolen vehicle check

## When to use

- "chori ki gaadi to nahi"
- "Help me with this: stolen vehicle check"

## What you need

Vehicle number, chassis and engine number from the RC and from the vehicle itself, and the state.
If something is missing, ask for it before starting.

## Steps

1. Ask the vehicle number, the state and the seller's RC copy.
2. Open https://vahan.parivahan.gov.in/ and search the vehicle. Check that the portal's owner state, make, model and registration date match the RC.
3. Check the state police citizen portal for a stolen-vehicle search. Use the link from the state police website; this skill has no fixed URL for it.
4. Compare chassis and engine numbers on the RC with the ones stamped on the vehicle (ask the user to photograph them).
5. A clean search is not proof the vehicle is not stolen. Say so and suggest asking the nearest police station.
6. If the page asks for a captcha, stop and ask the user to type it. Never solve it yourself.
7. If an OTP is sent to the Aadhaar-linked or registered mobile, ask the user to type it in the browser or send it in chat for this one use.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.


## Reply

Reply in the user's language, short, with the key fact first, then the next action.
Say what is unverified and tell the user to check the linked official page for fees, time limits and state rules.

## Sources

https://vahan.parivahan.gov.in/
https://parivahan.gov.in/
