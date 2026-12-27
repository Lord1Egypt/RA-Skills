---
name: in-dl-duplicate
description: Apply for a duplicate driving licence when it is lost or damaged, and know if an FIR or affidavit is needed (licence kho gaya, duplicate DL).
homepage: https://sarathi.parivahan.gov.in/sarathiservice/
metadata:
  {
    "openclaw": { "emoji": "🪪", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["drivers", "women"],
        "evidence": "https://saiindia.gov.in/webroot/uploads/download_audit_report/2025/Report-No.-8-of-2025_PA-on-RTO_UK_English_23-12-2025-signed-069b034a052dc00.75012488.pdf",
        "checked": "2026-12-19",
      },
  }
---

# Duplicate DL for a lost licence

## When to use

- "licence kho gaya"
- "duplicate DL kaise nikale"
- "Do I need an FIR for a lost driving licence?"

## What you need

The DL number if known (else the old application or DigiLocker copy), date of birth, and the state.

## Steps

1. Open https://sarathi.parivahan.gov.in/sarathiservice/ in the browser and select the user's state. Use the state where the licence was issued unless the page says otherwise. The portal is state-wise and needs a captcha or OTP to log in; If a captcha appears, ask the user to type it themselves or send it in chat for this one use; do not try to solve it.
2. Find the duplicate licence service. Read out whether the state requires an FIR or an affidavit and the other documents, as the page says; do not assume.
3. If the DL number is unknown, ask the user to look in DigiLocker or old papers; see `in-dl-digilocker-dl`.
4. Fill the form with confirmed details, and stop before submit.
5. After submit, tell the user to note the application number and track it with `in-dl-status-2`.
6. If the portal is down, errors out or looks different from these steps, do not guess: tell the user, and give the official link to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store the full licence, vehicle, Aadhaar or application number in memory or files; show only the last four characters back.

## Reply

Answer in the user's language. First line: what the user must bring (FIR, affidavit or neither). Then fee as shown on the page and next action.

## Sources

https://sarathi.parivahan.gov.in/sarathiservice/
