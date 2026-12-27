---
name: in-digilocker-verify-shared-doc
description: Check whether a document or QR code sent by a landlord, employer or customer is a genuine DigiLocker-issued document (DigiLocker verify, QR verify).
homepage: https://digilocker.gov.in
metadata:
  {
    "openclaw": { "emoji": "✅" },
    "india":
      {
        "area": "identity-docs",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["hr", "landlords", "shopkeepers"],
        "evidence": "https://www.freepressjournal.in/business/digilocker-crosses-7243-crore-users-umang-records-1166-crore-registrations-govt-informs-rajya-sabha",
        "checked": "2026-12-19",
      },
  }
---

# Verify a DigiLocker-shared document

## When to use

- "Kya yeh DigiLocker certificate asli hai?"
- "यह डिजिलॉकर वाला प्रमाण पत्र असली है या नकली?"
- "Is this DigiLocker certificate genuine?"

## What you need

The PDF or photo of the document, and the QR code or link if any. There is no open API, so verification happens on the official page or by the user scanning the QR.

## Steps

1. Read the document. Note the document type, issuer, name and the QR or URI, without repeating full ID numbers.
2. Tell the user to check it using the verify option on https://digilocker.gov.in (QR verify) or by scanning the QR with the DigiLocker or issuer's own app. Check the page itself, since the verify location may change.
3. Look for signs of a changed document: name or date fonts that differ, blurred QR, a link that does not go to a .gov.in site, or a mismatch between the printed fields and the verify result.
4. Never open a link from the document that looks like a shortener or a non-government address; say so.
5. If verification fails or the page is down, say you cannot confirm it. Ask the user to ask the sender to share it again from DigiLocker or to ask the issuer.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep uploaded scans, OTPs or passwords after the task ends.
Do not keep the document, its QR or the holder's details after answering.

## Reply

Answer in the user's language, short, with the key fact first.
First line: your reading, one of 'confirmed on the official page', 'could not be confirmed', or 'looks altered'. Say you only read the paper and cannot certify it. Then the next action.

## Sources

https://digilocker.gov.in
