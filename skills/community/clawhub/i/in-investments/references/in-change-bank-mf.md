---
name: in-change-bank-mf
description: Update bank, email or mobile on all mutual fund folios in one go through MFCentral (MFCentral, folio, KYC, change bank, mutual fund).
homepage: https://www.mfcentral.com/
metadata:
  {
    "openclaw": {
      "emoji": "🏦",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "investments",
      "access": "browser_login",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "salaried"
      ],
      "evidence": "https://www.businesstoday.in/personal-finance/news/story/rs-22-lakh-crore-unclaimed-funds-lie-idle-across-banks-epf-insurance-stocks-mfs-524958-2026-04-10",
      "checked": "2026-12-19"
    }
  }
---

# Change bank or mobile in folios

## When to use

- "MF me bank change karna hai"
- "Sab folios me mobile number kaise badlun?"
- "Update my email in all mutual fund folios"

## What you need

The user's own login on https://www.mfcentral.com/ (PAN and OTP to the registered mobile or email).
The new bank details, and a cancelled cheque or bank statement image if the page asks for proof.

## Steps

1. Ask the user what to change: bank, email or mobile, and for all folios or specific ones.
2. Open https://www.mfcentral.com/ and ask the user to log in with the OTP they receive.
3. Find the option to update folio details; read the page's own wording. List the folios it shows with the AMC name and last four digits of the folio number.
4. Fill only the fields the user asked to change. Show the new values back, with the bank account number as last four digits only, before moving on.
5. Upload only the proof the page asks for, from files the user sends.
6. After submission, note the reference the page shows and tell the user that each AMC may take time to confirm. Say to check the linked page for timelines.
7. On captcha, OTP, a folio that cannot be updated here, or a changed page, stop and tell the user to contact the AMC. If the portal is down or shows an error, tell the user, give the link, and suggest trying later; do not retry in a loop.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
Say what was changed or what is blocked, then the reference number if any, then the next action.

## Sources

https://www.mfcentral.com/
