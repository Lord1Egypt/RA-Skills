---
name: in-property-tax-pay-remote
description: Find municipal property tax due for a city flat and help pay it with your approval (BBMP, MCD, MCGM, property tax, house tax, NRI).
homepage: https://bbmptax.karnataka.gov.in
metadata:
  {
    "openclaw": { "emoji": "🏠", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "nri",
        "access": "browser_login",
        "languages": ["en", "hi", "kn", "mr", "ta"],
        "users": ["nris", "owners"],
        "evidence": "https://www.legalserviceindia.com/Legal-Articles/are-you-struggling-with-nri-property-management-in-india/",
        "checked": "2026-12-19",
      },
  }
---

# Municipal property tax due and payment

## When to use

- "Pay property tax for my Bengaluru flat"
- "Property tax kitna baaki hai?"
- "Mera ghar ka tax online bharna hai"

## What you need

The city and the property ID, assessment number or owner name as on the tax bill. If missing, ask for a photo of an old bill. The user must be logged in to the portal on their own machine.

## Steps

1. Pick the portal for the city: https://bbmptax.karnataka.gov.in (BBMP), https://propertytax.mcdonline.gov.in (MCD) or https://portal.mcgm.gov.in (Mumbai). For other cities ask the user for their municipal link.
2. Open it in the OpenClaw browser, find the property tax search or pay option, and enter the property ID as given by the user.
3. Read the amount due, the year, any rebate or penalty line, and the last payment date shown. Copy them as shown.
4. On captcha or OTP, ask the user to type it, or send it in chat for this one use.
5. Show the user the amount and property, and ask if they want to pay. Hand the payment page over to the user; they complete any UPI or card step.
6. After payment, ask the user to save the receipt, and offer to read it back.
7. If the portal is down or the details do not match, tell the user and give the portal link to retry. If a page has moved or looks different, do not guess: tell the user and give the linked official page to check.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep property IDs, card or bank numbers. Show only the last four digits back.

## Reply

Amount due and due date first, then whether the user wants to pay. After payment, confirm the receipt number.

## Sources

https://bbmptax.karnataka.gov.in
https://propertytax.mcdonline.gov.in
https://portal.mcgm.gov.in
