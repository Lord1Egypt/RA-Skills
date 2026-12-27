---
name: in-util-bpl-benefits
description: Find utility subsidies for a user's state and income group (LPG, power, water) on MyScheme and state portals (garib subsidy, BPL schemes, yojana).
homepage: https://www.myscheme.gov.in
metadata:
  {
    "openclaw": { "emoji": "🎁", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "utilities",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["bpl", "elders", "rural"],
        "evidence": "https://www.pmindia.gov.in/en/news_updates/cabinet-approves-continuation-of-targeted-subsidy-for-pradhan-mantri-ujjwala-yojana-consumers-for-2025-26-at-rs-12000-crore/",
        "checked": "2026-12-19",
      },
  }
---

# Utility subsidies finder

## When to use

- "Gareeb ko kya subsidy milti hai?"
- "BPL ke liye bijli aur gas ki yojana batao"
- Which utility subsidies can I get in my state?

## What you need

The user's state, rural or urban, rough income group or card type (for example BPL or ration card type), and the utility they ask about: LPG, electricity or water.

## Steps

1. Open https://www.myscheme.gov.in in the OpenClaw browser. No login is needed for search. If a captcha or OTP appears, ask the user to type it.
2. Use the search and filters for the user's state and category. Look for schemes about LPG, electricity or water.
3. For each scheme found, read the name, who it is for, the benefit and the how-to-apply section. Do not state an amount from memory.
4. For the central LPG subsidy, read the PIB release below and use in-lpg-subsidy-rules.
5. For state schemes, tell the user the state portal to check; read it from the MyScheme page, do not invent one.
6. Do not fill or submit any application. Say what documents are listed and where to apply.
7. If the portal is down or the page looks different from this description, say so, do not guess a value, and point the user to the linked official page to retry later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep income, ration card or Aadhaar details; use them only to filter.

## Reply

List the matching schemes first, each with who it is for and where to apply, then the documents.

## Sources

https://www.myscheme.gov.in
https://www.pmindia.gov.in/en/news_updates/cabinet-approves-continuation-of-targeted-subsidy-for-pradhan-mantri-ujjwala-yojana-consumers-for-2025-26-at-rs-12000-crore/
