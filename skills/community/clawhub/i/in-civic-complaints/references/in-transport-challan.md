---
name: in-transport-challan
description: Check an e-challan on Parivahan and explain or draft a contest of a wrong traffic challan (e-challan, traffic fine, vehicle number, challan check).
homepage: https://echallan.parivahan.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🚦", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "civic-complaints",
        "access": "browser_login",
        "languages": ["en", "hi"],
        "users": ["drivers", "owners"],
        "evidence": "https://parivahan.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Check and contest a traffic challan

## When to use

- "Mera challan check karo, gaadi number RJ14..."
- "Galat challan aaya hai, kaise contest karun?"
- "Check pending e-challan on my vehicle"

## What you need

The vehicle number, or the challan number or driving licence number.
For some searches the portal may ask for the last digits of the chassis or engine number; ask the user for them.
The user must be present for the captcha.

## Steps

1. Open https://echallan.parivahan.gov.in/ in the OpenClaw browser, on the user's own machine.
2. Choose the check-challan option and select the search type (vehicle number, challan number or DL number).
3. Type the details the user gave. Stop at the captcha and ask the user to type it. Never guess it.
4. Read the result: challan number, date, place, offence, amount and status. Do not press any pay button.
5. If the page is down, changed, or shows no record, say so and ask the user to try later or check the state transport department portal linked from https://parivahan.gov.in/.
6. If the challan looks wrong (wrong vehicle, date or place, or already paid), explain the portal's contest or grievance option as shown on the official page and draft a short written request with the challan number, facts and proofs (RC copy, payment receipt, photos). Rajasthan users use the same portal.
7. Never state a fine, deadline or court outcome from memory; read it from the portal or the challan notice.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full driving licence, Aadhaar, PAN or bank account numbers; show only the last four digits.
Keep the vehicle number only for this chat.

## Reply

Answer in the user's language.
First line: how many challans are pending and the total shown.
Then each challan on its own line, then the next action, for example "Want me to draft a contest?".
Say that this is not legal advice.

## Sources

https://echallan.parivahan.gov.in/
https://parivahan.gov.in/
