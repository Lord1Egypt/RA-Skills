---
name: in-pf-kyc-update
description: Fix a UAN KYC mismatch in name, DOB, gender, bank or Aadhaar using KYC or Joint Declaration (PF me naam galat, DOB correction UAN).
homepage: https://unifiedportal-mem.epfindia.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "🪪",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "employment-labour",
      "access": "browser_login",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "salaried"
      ],
      "evidence": "https://www.tribuneindia.com/news/business/epf-claim-rejections-leave-millions-in-limbo-kustodian-helps-recover-stuck-funds/",
      "checked": "2026-12-19"
    }
  }
---

# Fix UAN KYC mismatch

## When to use

- "PF me naam galat hai"
- "DOB correction UAN"
- "My name differs between Aadhaar and PF, how to fix?"

## What you need

The user's UAN login (OTP), a photo of the Aadhaar or other proof, and what is wrong in the PF record.

## Steps

1. Ask which field is wrong: name, date of birth, gender, bank, or Aadhaar link.
2. Open https://unifiedportal-mem.epfindia.gov.in/ in the OpenClaw browser. Open the page in the OpenClaw browser and ask the user to log in themselves; if a captcha or OTP appears, ask the user to type it. Never ask for or store the password.
3. For KYC fields open Manage, then KYC. Read the current values and compare them with the document the user sends.
4. For name, DOB or gender corrections, open Manage, then Joint Declaration. Read the page for the documents needed and the approval path; the employer often has to approve. Tell the user what to ask HR.
5. Fill only values from the user's documents. Stop at the last page, show all values and wait for the user's yes.
6. After submit, note the request ID. Offer `in-pf-claim-status` or `in-pf-grievance-draft` if stuck. If the portal is down, shows an error or has changed, tell the user, do not guess, and ask them to try later or use the official page linked below.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Show UAN, Aadhaar and bank numbers only as last four digits. Never store full Aadhaar, PAN, UAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, key fact first. Say what mismatches, what fix route applies, then the next step.

## Sources

https://unifiedportal-mem.epfindia.gov.in/
https://www.tribuneindia.com/news/business/epf-claim-rejections-leave-millions-in-limbo-kustodian-helps-recover-stuck-funds/
