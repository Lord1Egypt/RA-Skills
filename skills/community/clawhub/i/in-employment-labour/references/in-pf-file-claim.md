---
name: in-pf-file-claim
description: Assist with filing a PF withdrawal claim (Form 19, 31, 10C) on the user's EPFO login, with the user approving before submit (PF nikalna, PF withdrawal).
homepage: https://unifiedportal-mem.epfindia.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "📝",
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

# File PF claim online (assisted)

## When to use

- "PF nikalna hai"
- "Apply PF withdrawal after leaving job"
- "PF ka composite claim bharna hai"

## What you need

The user's UAN login (OTP), the claim type, and a check that KYC, bank and the exit date are in order. Use `in-pf-withdraw-guide` if the user does not know the type.

## Steps

1. If the claim type is unknown, run `in-pf-withdraw-guide` first.
2. Open https://unifiedportal-mem.epfindia.gov.in/ in the OpenClaw browser. Open the page in the OpenClaw browser and ask the user to log in themselves; if a captcha or OTP appears, ask the user to type it. Never ask for or store the password.
3. Go to Online Services, then Claim (Form-31, 19, 10C). Read the page and fill only what the user confirms.
4. Check that the bank account and KYC shown match the user's own. If the page shows a mismatch or a missing exit date, stop and use `in-pf-kyc-update` or tell the user to ask the employer.
5. Choose the claim type the user decided on. Ask for any cheque or document the page asks for; the user uploads it.
6. At the last page, show every value and the bank account last four digits, and wait for the user's yes before submit.
7. After submit, note the claim ID and offer `in-pf-claim-status`. If the portal is down, shows an error or has changed, tell the user, do not guess, and ask them to try later or use the official page linked below.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Show UAN and bank numbers only as last four digits. Never store full Aadhaar, PAN, UAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, key fact first. Say whether the claim was submitted or only prepared, with the claim ID if any, then the next step.

## Sources

https://unifiedportal-mem.epfindia.gov.in/
https://www.tribuneindia.com/news/business/epf-claim-rejections-leave-millions-in-limbo-kustodian-helps-recover-stuck-funds/
