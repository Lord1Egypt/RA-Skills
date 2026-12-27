---
name: in-pf-claim-status
description: Track the status of a PF withdrawal or transfer claim and explain what stage it is at (PF claim status, claim kahan atka, track claim).
homepage: https://unifiedportal-mem.epfindia.gov.in/memberinterface/
metadata:
  {
    "openclaw": {
      "emoji": "🔎",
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

# Track PF claim status

## When to use

- "mera PF claim kahan atka hai"
- "PF claim status batao"
- "Track my PF withdrawal claim"

## What you need

The user's UAN login (OTP). The claim ID if the user has it.

## Steps

1. Open https://unifiedportal-mem.epfindia.gov.in/memberinterface/ in the OpenClaw browser. Open the page in the OpenClaw browser and ask the user to log in themselves; if a captcha or OTP appears, ask the user to type it. Never ask for or store the password.
2. Open the Track Claim Status page under the online services menu. Read the claim ID, type, date and current stage.
3. Explain the stage in plain words: submitted, with employer, with EPFO, approved, paid or rejected. Use the page's own wording.
4. If the claim is with the employer for a long time, suggest the user ask HR. If rejected, use `in-pf-claim-rejected-why`.
5. If there is no claim listed, say so and do not guess. If the portal is down, shows an error or has changed, tell the user, do not guess, and ask them to try later or use the official page linked below.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Show UAN and bank numbers only as last four digits. Never store full Aadhaar, PAN, UAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, key fact first. Give the stage and date first, then what to do next.

## Sources

https://unifiedportal-mem.epfindia.gov.in/memberinterface/
https://pib.gov.in/PressReleasePage.aspx?PRID=2136592
