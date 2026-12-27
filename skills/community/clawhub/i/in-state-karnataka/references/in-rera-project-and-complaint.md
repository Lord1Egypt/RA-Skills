---
name: in-rera-project-and-complaint
description: Check whether a Karnataka real estate project or agent is K-RERA registered, see its status and file a homebuyer complaint (RERA, flat, builder).
homepage: https://rera.karnataka.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "🏗️",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "state-karnataka",
      "access": "browser_login",
      "languages": [
        "kn",
        "en"
      ],
      "users": [
        "homebuyers",
        "investors"
      ],
      "evidence": "https://rera.karnataka.gov.in/",
      "checked": "2026-12-19"
    }
  }
---

# K-RERA project check and complaint

## When to use

- "ee flat project RERA registered ideya?"
- "Karnataka RERA complaint kaise file kare"
- "Ee flat project RERA registered ideya?"
- "Karnataka RERA complaint kaise file kare"

## What you need

The project name, builder name or RERA number, and for a complaint the booking papers, payment receipts and the problem in a line. The user logs in for the complaint.

## Steps

1. Open https://rera.karnataka.gov.in and use Know Project Status or Know your agent. There is no documented API. If the page is down or changed, say so.
2. Search by project or agent name or by RERA number the user gave. Show what you will enter and wait for confirm.
3. If a captcha or OTP appears, stop and let the user type it.
4. Read the result: registration number, validity, promoter, status and any complaints shown. Say clearly if the project is not found.
5. For a complaint, open Complaint Registration, read the fields and fee shown, and ask the user to log in themselves.
6. Fill only what the user gives: parties, project, relief sought and the documents. Show every field and wait for yes.
7. After the user approves, submit once, read the complaint number and give it back.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep payment, bank or ID details from the papers after the chat.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in Kannada, Hindi or English as the user writes. First line: registered or not and validity, then the complaint steps if needed.

## Sources

https://rera.karnataka.gov.in/
