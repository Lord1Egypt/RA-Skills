---
name: in-ration-card-ekyc
description: Explain NFSA ration eKYC in Rajasthan, fix wheat not received and complain about a dealer (ration nahi mil raha, e-PoS, eKYC, fair price shop)
homepage: https://food.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🍚", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "families"],
        "evidence": "https://food.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Ration eKYC and e-PoS help

## When to use

- "ration nahi mil raha, kya karu?"
- "Ration eKYC kaise hota hai?"
- "My e-PoS fingerprint is not matching at the ration shop"

## What you need

The ration card number or Jan Aadhaar, the shop name or area, and what happened (no stock, biometric fail, name missing).
Ask for a photo of any slip or message from the shop.

## Steps

1. Open https://food.rajasthan.gov.in in the OpenClaw browser and find the eKYC and the ration card status sections.
2. Read what the page says about eKYC: who must do it and where. Tell the user the route as printed.
3. For no ration: find out whether the card is active and whether eKYC is done, then tell the user the usual causes (eKYC pending, name not seeded, biometric failure) and let them confirm which fits.
4. For a biometric failure, say the page's alternate route if one is given; if not, tell the user to ask the shop or the local food office.
5. For a dealer complaint, find the complaint or grievance link on the page and draft the text; the user can also use the `in-rajasthan-sampark-complaint` skill.
6. Ask the user to type any OTP or captcha, and stop at the review page.
7. If the page is down, shows a maintenance notice or loads blank, stop, tell the user, and suggest trying again later; do not retry in a loop.
8. If the page layout or menu names differ from these steps, say so, use the closest matching link on the official page, and do not guess at fields you cannot see.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep Aadhaar, PAN, bank account, ID or phone numbers from the chat; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: the likely cause and fix. Then who to contact and the link.

## Sources

https://food.rajasthan.gov.in
