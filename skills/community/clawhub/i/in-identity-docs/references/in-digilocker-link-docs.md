---
name: in-digilocker-link-docs
description: Pull issued documents (DL, RC, marksheets, insurance) into the user's DigiLocker by entering the numbers (DigiLocker add document, RC).
homepage: https://digilocker.gov.in
metadata:
  {
    "openclaw": { "emoji": "🔗", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["drivers", "salaried", "students"],
        "evidence": "https://www.freepressjournal.in/business/digilocker-crosses-7243-crore-users-umang-records-1166-crore-registrations-govt-informs-rajya-sabha",
        "checked": "2026-12-19",
      },
  }
---

# Add missing documents to DigiLocker

## When to use

- "RC DigiLocker me add karo"
- "डिजिलॉकर में मार्कशीट जोड़नी है"
- "Add my CBSE marksheet to DigiLocker"

## What you need

The document type, the issuer (for example the transport department or the board), the document number, and the user's DigiLocker login with the OTP typed by the user.

## Steps

1. Open https://digilocker.gov.in in the OpenClaw browser and sign in as the user; the user types the OTP.
2. Go to 'Search Documents' and pick the issuer or category. Issuers listed vary; read the list the page shows.
3. Enter the fields the page asks for (for example number, year, roll number, name). Take them only from what the user gives or sends.
4. Press the fetch or search button, check the result is the user's document, then choose to save it to the account after approval.
5. If no record is found, check the number and spelling with the user; if it still fails, the issuer may not have shared the record yet, so tell the user to ask the issuing office.
6. On a captcha, OTP, outage or changed page, tell the user and give the link.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep uploaded scans, OTPs or passwords after the task ends.

## Reply

Answer in the user's language, short, with the key fact first.
First line: added or not, and which document. Then the next action.

## Sources

https://digilocker.gov.in
