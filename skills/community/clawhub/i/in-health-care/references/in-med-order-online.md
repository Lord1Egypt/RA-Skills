---
name: in-med-order-online
description: Reorder repeat medicines from the user's own pharmacy app or site after login and approval, never paying for them (1mg, PharmEasy, Apollo, reorder).
homepage: https://newsonair.gov.in/over-104-crore-health-records-linked-to-over-93-crore-abha-accounts/
metadata:
  {
    "openclaw": { "emoji": "🛒", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "health-care",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders"],
        "evidence": "https://newsonair.gov.in/over-104-crore-health-records-linked-to-over-93-crore-abha-accounts/",
        "checked": "2026-12-19",
      },
  }
---

# Reorder repeat medicines

## When to use

- "wahi dawai phir se mangwao"
- "Reorder my BP tablets from my pharmacy app"
- "Pichhle order jaisa dawai order kar do"

## What you need

Which pharmacy the user uses (1mg, PharmEasy, Apollo or another), a valid prescription if the pharmacy needs one, and the user to log in.

## Steps

1. Open the pharmacy site or app the user names. Do not choose a pharmacy for them.
2. Let the user log in. If a captcha or OTP appears, stop and ask the user to type it themselves or send it in chat for this one use.
3. Open the order history and find the earlier order the user means. Read back each medicine, strength, quantity and price.
4. Add the same items to the cart. Do not add extras or substitutes. If an item is out of stock, say so and ask the user.
5. Check the delivery address, total and any prescription upload. Stop and follow the Approval section before placing the order. The user completes payment themselves; you never pay.
6. After the user places it, read back the order number and delivery date.
7. If the portal is down or times out, say so, give the linked page and ask the user to try again later. If the page layout differs from these steps, describe what you see, do not guess field meanings, and ask the user.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Say what is in the cart and the total, then ask for the yes. After ordering, give the order number and date.

## Sources

https://newsonair.gov.in/over-104-crore-health-records-linked-to-over-93-crore-abha-accounts/
