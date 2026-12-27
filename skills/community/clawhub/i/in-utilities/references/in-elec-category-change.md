---
name: in-elec-category-change
description: Fix a wrong commercial tariff on a home or a home office meter, or request the right category (ghar ka meter commercial, tariff category change)
homepage: https://forumofregulators.gov.in/Data/Reports/FoR%20Consumer%20Protection%20Study%20Report.pdf
metadata:
  {
    "openclaw": { "emoji": "🏪", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "utilities",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["home business", "shopkeepers"],
        "evidence": "https://forumofregulators.gov.in/Data/Reports/FoR%20Consumer%20Protection%20Study%20Report.pdf",
        "checked": "2026-12-19",
      },
  }
---

# Tariff category correction

## When to use

- "Ghar ka meter commercial laga diya, kya karu?"
- "Change my meter from commercial to domestic"

## What you need

A recent bill showing the tariff category, proof of use (such as address proof or a photo of the premises), and the discom name.

## Steps

1. Read the tariff category on the bill (domestic, commercial or other).
2. Open the discom's service request page for category or tariff change in the OpenClaw browser. Names differ by discom.
3. Open the OpenClaw browser and let the user sign in themselves; never ask for the password in chat.
4. Fill: consumer number, present category, requested category, reason, and attach the documents the page lists.
5. Say that the state supply code decides which uses count as domestic, and to check that on the state commission site or the discom page.
6. If the discom refuses, point to `in-elec-cgrf-file`.
7. If the portal is down, shows a captcha or OTP, or the page layout has changed, say so, ask the user to type the captcha or OTP, and fall back to the linked official page or the discom's helpline printed on the bill.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, or the discom password, in memory or files; show only the last four digits back.
Keep the consumer number only if the user agrees to it being saved.

## Reply

Answer in the user's language, short.
Say what was found on the bill, then the request status or the next step.

## Sources

https://forumofregulators.gov.in/Data/Reports/FoR%20Consumer%20Protection%20Study%20Report.pdf
