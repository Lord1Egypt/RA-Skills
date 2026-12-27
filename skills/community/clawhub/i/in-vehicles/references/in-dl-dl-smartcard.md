---
name: in-dl-dl-smartcard
description: Track the printing and dispatch of a DL or RC smart card by India Post using Sarathi status and the consignment number (DL card kab aayega, speed post).
homepage: https://sarathi.parivahan.gov.in/sarathiservice/
metadata:
  {
    "openclaw": { "emoji": "📬", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["drivers"],
        "evidence": "https://saiindia.gov.in/webroot/uploads/download_audit_report/2025/Report-No.-8-of-2025_PA-on-RTO_UK_English_23-12-2025-signed-069b034a052dc00.75012488.pdf",
        "checked": "2026-12-19",
      },
  }
---

# Track a DL or RC smart card

## When to use

- "DL card kab aayega"
- "RC smart card not received"
- "Track my licence card"

## What you need

The application number and date of birth, or the speed post number if the user already has it.

## Steps

1. Open https://sarathi.parivahan.gov.in/sarathiservice/ in the browser, select the state and open the application status service; enter the application number and date of birth. If a captcha appears, ask the user to type it themselves or send it in chat for this one use; do not try to solve it.
2. Read the status: printed, dispatched or still processing. If a speed post or consignment number is shown, note it.
3. Open the India Post tracking page, https://www.indiapost.gov.in/_layouts/15/dop.portal.tracking/trackconsignment.aspx, enter the number and read the latest event. Solve its captcha with the user as above.
4. If it was not dispatched, or was returned, tell the user to contact the issuing RTO using the contact on the state page. Do not promise dates.
5. If the portal is down, errors out or looks different from these steps, do not guess: tell the user, and give the official link to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store the full licence, vehicle, Aadhaar or application number in memory or files; show only the last four characters back.

## Reply

Answer in the user's language. First line: where the card is now. Then the next action.

## Sources

https://sarathi.parivahan.gov.in/sarathiservice/
https://www.indiapost.gov.in/_layouts/15/dop.portal.tracking/trackconsignment.aspx
