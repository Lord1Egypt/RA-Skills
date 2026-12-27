---
name: in-digilocker-fetch-doc
description: Log in to the user's DigiLocker and fetch an issued document (Aadhaar, PAN, driving licence, marksheet) as a PDF (DigiLocker, e-Aadhaar, PAN card).
homepage: https://digilocker.gov.in
metadata:
  {
    "openclaw": { "emoji": "🗂️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["all adults", "salaried", "students"],
        "evidence": "https://www.freepressjournal.in/business/digilocker-crosses-7243-crore-users-umang-records-1166-crore-registrations-govt-informs-rajya-sabha",
        "checked": "2026-12-19",
      },
  }
---

# Fetch a document from DigiLocker

## When to use

- "Mera PAN card DigiLocker se nikaal do"
- "डिजिलॉकर से आधार डाउनलोड करना है"
- "Get my driving licence PDF from DigiLocker"

## What you need

Which document the user wants, and the user's DigiLocker account (mobile number or Aadhaar and 6-digit PIN). The user types the OTP.

## Steps

1. Open https://digilocker.gov.in in the OpenClaw browser and sign in as the user. The user types the OTP and PIN; never ask them to tell you the PIN.
2. Open the 'Issued Documents' section and find the document the user asked for. If it is not there, check 'Search Documents' (see `in-digilocker-link-docs`).
3. Open it and use the download or PDF option. Save it only where the user says.
4. On a captcha, OTP, outage or changed page, tell the user and give the link. If the account is locked or the PIN is forgotten, point the user to the reset option on the sign-in page.
5. Check the PDF opens and is the right document and name; say what you downloaded, without reading out full ID numbers.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep uploaded scans, OTPs or passwords after the task ends.

## Reply

Answer in the user's language, short, with the key fact first.
First line: done or not, and which file. Then where it is saved and the next action.

## Sources

https://digilocker.gov.in
https://digilocker.gov.in/web/partners/introductions
