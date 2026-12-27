---
name: in-water-bill
description: Check and pay a Gujarat municipal water and drainage bill, for example on the Ahmedabad municipal portal (pani bill, water tax, drainage bill, AMC).
homepage: https://ahmedabadcity.gov.in
metadata:
  {
    "openclaw": { "emoji": "🚰", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-gujarat",
        "access": "browser_login",
        "languages": ["gu", "hi", "en"],
        "users": ["households"],
        "evidence": "https://ahmedabadcity.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Water and drainage bill

## When to use

- "pani bill kevi rite bharvu?"
- "Mera paani ka bill kitna aaya hai?"
- "Water bill due date batao"

## What you need

The city, the connection or consumer number from the old bill, or the owner name and address.
Ask for anything missing before you start.

## Steps

1. Open the municipal portal. For Ahmedabad it is https://ahmedabadcity.gov.in. For another city, ask the user for the municipality's official site.
2. Find the water or drainage bill page (look for bill payment, water tax).
3. Enter the connection number or search by name and address. Ask the user to type any captcha.
4. Read the amount due, period, due date and any penalty shown. Do not compute your own numbers.
5. To pay, show the amount and consumer, and wait for approval; the user completes the bank or UPI step. Save the receipt number. If a captcha or OTP appears, stop and ask the user to type it; never guess it. If the portal is down, shows an error or looks different from these steps, tell the user, give the official link and ask them to retry later or check the page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep Aadhaar, PAN, bank account, card or mobile numbers beyond this chat; show only the last four digits back. Do not save login details.

## Reply

Answer in the user's language (Gujarati, Hindi or English).
Say the amount due and last date first, then how to pay.

## Sources

https://ahmedabadcity.gov.in
