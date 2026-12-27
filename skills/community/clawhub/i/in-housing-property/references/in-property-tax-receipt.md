---
name: in-property-tax-receipt
description: Download a paid property tax receipt or no-dues certificate needed for a loan or sale (property tax receipt, no dues, sampatti kar rasid)
homepage: https://citizenmatters.in/bbmp-denies-existence-of-glitches-in-property-tax-system/
metadata:
  {
    "openclaw": { "emoji": "📄", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "housing-property",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["homeowners"],
        "evidence": "https://citizenmatters.in/bbmp-denies-existence-of-glitches-in-property-tax-system/",
        "checked": "2026-12-19",
      },
  }
---

# Download property tax receipt

## When to use

- "Property tax ki receipt chahiye"
- "No dues certificate for my bank loan, property tax"
- "Download my last year's property tax receipt"

## What you need

The city, the property ID or the old receipt number, and the years needed. Ask for the portal name printed on the bill if the city is unknown.

## Steps

1. Find the city's official property tax portal; the user's old bill, SMS or receipt names it. Do not use unofficial sites.
2. Open it in the OpenClaw browser and find the receipt, payment history or no-dues option. Search by property ID or receipt number.
3. If a captcha or OTP appears, stop and ask the user to type it themselves, or to send it in chat for this one use.
4. Choose the year the user needs and download the PDF. Check the owner name, property ID, year and paid amount on the receipt.
5. If no receipt is listed, check whether the tax was paid; if not, say dues must be cleared first, and offer `in-property-tax-due`.
6. Send the PDF to the user in chat. If the bank wants a no-dues certificate, say that some cities issue it separately; check the portal.
7. If the portal is down, shows an error or no longer matches these steps, say so, do not guess, and send the user to the official page linked below to check it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the downloaded receipt or the property ID after sending it. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language. First line: receipt found for which year and amount. Then the file and the next action.

## Sources

https://citizenmatters.in/bbmp-denies-existence-of-glitches-in-property-tax-system/
