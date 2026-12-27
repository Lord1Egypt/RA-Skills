---
name: in-pf-transfer
description: Transfer PF from an old employer's account to the new UAN and find the old member ID (purana PF transfer, Form 13, One Member One EPF Account).
homepage: https://unifiedportal-mem.epfindia.gov.in/memberinterface/
metadata:
  {
    "openclaw": {
      "emoji": "🔁",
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
        "job switchers",
        "salaried"
      ],
      "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2136592",
      "checked": "2026-12-19"
    }
  }
---

# Transfer PF from old employer

## When to use

- "purana PF transfer kaise kare"
- "Form 13 kya hai"
- "Transfer my old PF to my current account"

## What you need

The user's UAN login (OTP), the old employer name and, if known, the old member ID. A passbook or old payslip can help find it.

## Steps

1. Open https://unifiedportal-mem.epfindia.gov.in/memberinterface/ in the OpenClaw browser. Open the page in the OpenClaw browser and ask the user to log in themselves; if a captcha or OTP appears, ask the user to type it. Never ask for or store the password.
2. Check View, then Service History, for the old member ID and dates. Read it with the user.
3. Open the One Member One EPF Account (Transfer) page. Read the page, as the layout can change.
4. Choose the previous account, confirm the details the page shows, and pick the approver the page offers (current or previous employer).
5. At the last step, show the request and wait for the user's yes before submitting. The user types the OTP.
6. After submit, note the request ID and offer `in-pf-claim-status`. If the portal is down, shows an error or has changed, tell the user, do not guess, and ask them to try later or use the official page linked below.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Show UAN and member IDs only as last four digits. Never store full Aadhaar, PAN, UAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, key fact first. Say the old and new account and whether the transfer was submitted, then the next step.

## Sources

https://unifiedportal-mem.epfindia.gov.in/memberinterface/
https://pib.gov.in/PressReleasePage.aspx?PRID=2136592
