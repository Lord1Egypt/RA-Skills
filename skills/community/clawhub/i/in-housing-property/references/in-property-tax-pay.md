---
name: in-property-tax-pay
description: Pay property tax online with early-payment rebate, pausing for your approval before payment (property tax pay, sampatti kar bharna, rebate)
homepage: https://mcdonline.nic.in
metadata:
  {
    "openclaw": { "emoji": "💳", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "housing-property",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["homeowners", "shopkeepers"],
        "evidence": "https://citizenmatters.in/bbmp-denies-existence-of-glitches-in-property-tax-system/",
        "checked": "2026-12-19",
      },
  }
---

# Pay property tax

## When to use

- "Property tax bharna hai"
- "Pay my property tax before the rebate ends"
- "Sampatti kar online jama karna hai"

## What you need

The city, the property ID and the payment method the user will use themselves (UPI app, net banking or card).

## Steps

1. Open the city's portal. Examples: https://mcdonline.nic.in, https://ptax.mcgm.gov.in, https://bbmptax.karnataka.gov.in, https://ptax.ghmc.gov.in. For other cities, ask for the portal on the bill.
2. Search the property with the property ID and read the dues as in `in-property-tax-due`. Check the owner name matches the user.
3. Read the rebate line if the page shows one and the last date for it. Do not promise a rebate; use what the page shows.
4. Show the amount, the years it covers and the property. Wait for the approval below.
5. Go to the payment page. The user completes payment in their own UPI app or bank page. You never enter a PIN or card data.
6. If a captcha or OTP appears, stop and ask the user to type it themselves, or to send it in chat for this one use.
7. After payment, download the receipt the portal gives and read out the transaction or receipt number. Offer `in-property-tax-receipt`.
8. If the payment page fails or the amount is debited without a receipt, tell the user to keep the bank message and contact the municipal office; do not pay twice.
9. If the portal is down, shows an error or no longer matches these steps, say so, do not guess, and send the user to the official page linked below to check it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep property IDs or card or UPI details after the chat. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language. First line: paid or not, with the amount and receipt number. Then the next action.

## Sources

https://mcdonline.nic.in
https://ptax.mcgm.gov.in
https://bbmptax.karnataka.gov.in
https://ptax.ghmc.gov.in
https://citizenmatters.in/bbmp-denies-existence-of-glitches-in-property-tax-system/
