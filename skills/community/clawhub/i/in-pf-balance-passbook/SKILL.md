---
name: in-pf-balance-passbook
description: Explain a PF passbook PDF or check balance on the member passbook portal (PF balance, passbook, UAN, EPF kitna jama).
homepage: https://passbook.epfindia.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "📒"
    },
    "india": {
      "area": "employment-labour",
      "access": "document",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "elders",
        "salaried"
      ],
      "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2136592",
      "checked": "2026-12-19"
    }
  }
---

# Check PF balance and passbook

## When to use

- "mera PF balance kitna hai"
- "PF passbook samjhao"
- "Read this passbook PDF and tell me total balance"

## What you need

The passbook PDF downloaded by the user. If the user has none, explain how to get it.

## Steps

1. If the user has no PDF: tell them to log in at https://passbook.epfindia.gov.in/ with UAN, password and captcha, choose the member ID and download the passbook. They type the captcha and OTP; you do not log in for them. Missed-call and SMS services exist on https://www.epfo.gov.in/ but cannot be used by you.
2. Read the PDF: member ID, establishment, and each month's wages, employee share, employer share, pension share and any transfer-in entries.
3. Compute the total balance and the latest closing balance. Show interest credits as separate lines.
4. Flag months with a missing credit or a sudden drop, and offer `in-pf-contribution-check`.
5. If the PDF is password protected, ask the user to remove the protection or type the text. If the portal is down, shows an error or has changed, tell the user, do not guess, and ask them to try later or use the official page linked below.

## Privacy

Show UAN and Aadhaar only as last four digits. Do not keep the passbook after the answer. Never store full Aadhaar, PAN, UAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, key fact first. Give total balance and date first, then the last three contributions, then any flagged gap.

## Sources

https://passbook.epfindia.gov.in/
https://www.epfo.gov.in/
https://pib.gov.in/PressReleasePage.aspx?PRID=2136592
