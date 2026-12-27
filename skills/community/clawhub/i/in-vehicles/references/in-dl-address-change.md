---
name: in-dl-address-change
description: Change the address on a driving licence on Sarathi, including after moving to another state (DL address change, shifted city, Aadhaar address).
homepage: https://sarathi.parivahan.gov.in/sarathiservice/
metadata:
  {
    "openclaw": { "emoji": "🏠", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["migrants", "students", "workers"],
        "evidence": "https://saiindia.gov.in/webroot/uploads/download_audit_report/2025/Report-No.-8-of-2025_PA-on-RTO_UK_English_23-12-2025-signed-069b034a052dc00.75012488.pdf",
        "checked": "2026-12-19",
      },
  }
---

# Change address on a driving licence

## When to use

- "DL me address change karna hai"
- "Shifted to Bengaluru, update my licence address"
- "Which documents do I need for DL address change?"

## What you need

Driving licence number, date of birth, the new address and its proof (Aadhaar-based proof is what the catalog notes; the page lists the accepted documents), and whether the move is within or across states.

## Steps

1. Open https://sarathi.parivahan.gov.in/sarathiservice/ in the browser and select the user's state. Use the state where the licence was issued unless the page says otherwise. The portal is state-wise and needs a captcha or OTP to log in; If a captcha appears, ask the user to type it themselves or send it in chat for this one use; do not try to solve it.
2. Find the service for change of address under the Driving Licence services. For a move to another state, read the page and say whether the new state's portal or the old one is to be used; do not assume.
3. Enter the DL number and date of birth. Read the documents and fee the page lists.
4. Compare the proof the user has with the list. If the Aadhaar address is used, the user completes the Aadhaar OTP themselves.
5. Fill the new address exactly as in the proof, show it to the user, and stop before submit.
6. If the portal is down, errors out or looks different from these steps, do not guess: tell the user, and give the official link to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store the full licence, vehicle, Aadhaar or application number in memory or files; show only the last four characters back. Do not keep address proof copies.

## Reply

Answer in the user's language. First line: whether this can be done online for their case. Then the document list, fee as shown on the page, and next action.

## Sources

https://sarathi.parivahan.gov.in/sarathiservice/
