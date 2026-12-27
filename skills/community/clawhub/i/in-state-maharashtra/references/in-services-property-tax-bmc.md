---
name: in-services-property-tax-bmc
description: Check municipal property tax dues and pay for BMC Mumbai or PMC Pune (property tax bharaycha, BMC, PMC, MCGM)
homepage: https://propertytax.punecorporation.org
metadata:
  {
    "openclaw": { "emoji": "💰", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-maharashtra",
        "access": "browser_login",
        "languages": ["mr", "hi", "en"],
        "users": ["owners"],
        "evidence": "https://mcgm.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Property tax payment (BMC/PMC)

## When to use

- "property tax bharaycha"
- "Mera property tax kitna baki hai"
- "Pay my Pune property tax"

## What you need

The city (Mumbai or Pune), and the property's account or assessment number from an old bill. A photo of the last bill works.

## Steps

1. Ask the city. Mumbai: start from https://mcgm.gov.in and follow its property tax link. Pune: https://propertytax.punecorporation.org.
2. Read the user's old bill if sent and note the property number, owner name and period.
3. On the portal, search with the property number. Ask the user to type any captcha or OTP.
4. Read the amount due, period, any rebate or penalty line and the due date shown. Quote them as printed.
5. To pay, show the user the amount and property, and wait for their yes. Payment itself is done by the user on the gateway; you never enter a PIN. Save the receipt number afterward.
6. If the site is down, shows an error or looks different from these steps, stop, tell the user, and point them to the linked official page to try later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short. Put the key fact first, then the next action, and the link to check.

## Sources

https://mcgm.gov.in
https://propertytax.punecorporation.org
