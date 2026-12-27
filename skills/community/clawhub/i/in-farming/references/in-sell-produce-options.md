---
name: in-sell-produce-options
description: Compare ways to sell a crop (local mandi, eNAM, FPO, direct buyer, MSP) with costs and steps (apni fasal kahan bechun, eNAM, mandi bhav)
homepage: https://enam.gov.in
metadata:
  {
    "openclaw": { "emoji": "🚜" },
    "india":
      {
        "area": "farming",
        "access": "public_page",
        "languages": ["hi", "en", "te"],
        "users": ["farmers", "women farmers"],
        "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2251543",
        "checked": "2026-12-19",
      },
  }
---

# Where and how to sell my produce

## When to use

- "Apni sabzi kahan bechun?"
- "Haldi online kaise bechein?"
- "How to sell turmeric online?"
- The user sends a related document, photo or screenshot.

## What you need

The crop, quantity, state and district, how soon it must be sold, and whether it can be stored.
Ask for the nearest mandi if the user knows it.

## Steps

1. Ask the crop, quantity and location.
2. List the options that fit: local mandi, eNAM (https://enam.gov.in), an FPO, a direct buyer, and MSP procurement if the crop has an MSP.
3. For each option, state the main costs the user should ask about: transport, mandi fee, commission, grading and payment time. Do not quote fees or rates from memory; say they differ by state and to check the mandi or portal.
4. For recent prices, use `web_fetch` on the Agmarknet price data when available; if it fails, tell the user to check eNAM or the local mandi board.
5. Explain the steps to start with eNAM: register on the portal and use a mandi that is on eNAM. Tell the user to check the portal for the current process.
6. Recommend a shortlist of two options with the reason, and leave the choice to the user.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Keep only the crop, state and district if the user agrees to follow-up.

## Reply

Answer in the user's language, short.
First line: the key fact (status, amount, price or yes/no), then the next action.

## Sources

https://enam.gov.in
https://pib.gov.in/PressReleasePage.aspx?PRID=2251543
