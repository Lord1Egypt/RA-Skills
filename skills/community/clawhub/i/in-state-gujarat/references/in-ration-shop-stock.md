---
name: in-ration-shop-stock
description: Show monthly ration entitlement in Gujarat and file a complaint on the Food and Civil Supplies site or helpline 1800-233-5500 (ration ketlu malse, PGRS).
homepage: https://dcs-dof.gujarat.gov.in/gu/home
metadata:
  {
    "openclaw": { "emoji": "🛒", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-gujarat",
        "access": "browser_login",
        "languages": ["gu", "hi", "en"],
        "users": ["low income"],
        "evidence": "https://dcs-dof.gujarat.gov.in/gu/home",
        "checked": "2026-12-19",
      },
  }
---

# Ration shop entitlement and complaints

## When to use

- "ration ketlu malse?"
- "Is mahine ration mein kitna anaj milega?"
- "Dukandar ration nahi de raha, complaint kaise karun?"

## What you need

The ration card number, the district, and for a complaint the shop name or number, the month and what went wrong.
Ask for anything missing before you start.

## Steps

1. Open https://dcs-dof.gujarat.gov.in/gu/home and find the entitlement page for the card type.
2. Read the monthly quota per person for the card type, and the rates the page shows. There is no live stock API, so say the shop's stock cannot be checked.
3. For a complaint, use the PGRS complaint link on the same site. The helpline 1800-233-5500 is also listed for this task.
4. Draft the complaint with the card number, shop, date and issue. Show it and wait for approval before submitting.
5. Note the complaint number. If a captcha or OTP appears, stop and ask the user to type it; never guess it. If the portal is down, shows an error or looks different from these steps, tell the user, give the official link and ask them to retry later or check the page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep Aadhaar, PAN, bank account, card or mobile numbers beyond this chat; show only the last four digits back. Do not save login details.

## Reply

Answer in the user's language (Gujarati, Hindi or English).
Give the quota first, then how to complain if the shop refused.

## Sources

https://dcs-dof.gujarat.gov.in/gu/home
