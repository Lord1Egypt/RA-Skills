---
name: in-jamabandi-nakal
description: Fetch a Rajasthan jamabandi nakal by district, tehsil, village and khasra or khata (Apna Khata, jamabandi, khatauni, khasra).
homepage: https://apnakhata.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🗺️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["farmers", "land-buyers", "rural"],
        "evidence": "https://apnakhata.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Jamabandi nakal

## When to use

- "apni jamabandi nakal nikalni hai"
- "khasra 123 ki jamabandi dikhao"
- "Find land records by owner name in Rajasthan"

## What you need

District, tehsil, village, and the khata or khasra number, or the owner's name. Ask for what is missing.

## Steps

1. Open https://apnakhata.rajasthan.gov.in in the OpenClaw browser and choose the jamabandi (nakal) search.
2. Select district, tehsil and village. Search by khasra, khata or owner name, whichever the user has. If a captcha or OTP appears, stop and ask the user to type it themselves.
3. Read the result: khata number, owners and shares, khasra, area. Save the result as a file for the user if the page allows.
4. The public view is for reading. A certified copy comes from an e-Mitra kiosk; the portal note says Rs 10 per page, so tell the user to confirm the fee at the kiosk.
5. For help reading the record, use `in-land-record-explainer`.
6. If the portal is down, slow or shows an error, say so, link the official page and ask the user to try later; do not retry in a loop.
7. If the page layout differs from these steps, describe what you see and ask the user, instead of guessing a field or button.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, Jan Aadhaar, bank account or card numbers; show only the last four digits back. Do not keep the user's login, OTP or captcha.

## Reply

Answer in the user's language.
First line: khata, khasra and owner names found. Then area and share, then the next action.

## Sources

https://apnakhata.rajasthan.gov.in
