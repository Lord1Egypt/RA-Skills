---
name: in-ration-card-status
description: Check a Gujarat ration card, NFSA status and entitlement on Digital Gujarat and the Food and Civil Supplies site (ration card ma naam, NFSA, antyodaya).
homepage: https://www.digitalgujarat.gov.in
metadata:
  {
    "openclaw": { "emoji": "📇", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-gujarat",
        "access": "browser_login",
        "languages": ["gu", "hi", "en"],
        "users": ["low income", "women"],
        "evidence": "https://dcs-dof.gujarat.gov.in/gu/home",
        "checked": "2026-12-19",
      },
  }
---

# Ration card status

## When to use

- "ration card ma naam che?"
- "Mera ration card active hai ya nahi?"
- "NFSA ration card status check karo"

## What you need

The ration card number or the head of family's name and district, and the user's login if the portal asks for one.
Ask for anything missing before you start.

## Steps

1. Open https://dcs-dof.gujarat.gov.in/gu/home and look for the ration card, NFSA or beneficiary search option.
2. If it does not offer a search, use https://www.digitalgujarat.gov.in and the user's citizen login for ration card services. ration.gujarat.gov.in was unreachable, so do not use it.
3. Enter the card number or search by name and district. Ask the user to type any captcha.
4. Read the card type, members listed and entitlement shown. Tell the user if a name is missing and offer the `in-ration-card-changes` skill.
5. If nothing is found, check the number with the user and suggest the local supply office or the official page. If a captcha or OTP appears, stop and ask the user to type it; never guess it. If the portal is down, shows an error or looks different from these steps, tell the user, give the official link and ask them to retry later or check the page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep Aadhaar, PAN, bank account, card or mobile numbers beyond this chat; show only the last four digits back. Do not save login details.

## Reply

Answer in the user's language (Gujarati, Hindi or English).
Say whether the name and card are found, then the entitlement, then the next step.

## Sources

https://dcs-dof.gujarat.gov.in/gu/home
https://www.digitalgujarat.gov.in
