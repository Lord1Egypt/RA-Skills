---
name: in-pf-claim-rejected-why
description: Read a PF claim rejection message and explain which KYC, name, DOB or bank mismatch to fix (PF claim reject, claim rejected reason, UAN).
homepage: https://www.epfo.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "❌"
    },
    "india": {
      "area": "employment-labour",
      "access": "document",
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

# Why was my PF claim rejected

## When to use

- "PF claim reject ho gaya kyun"
- "claim rejected reason samjhao"
- "My PF claim was rejected, what should I fix?"

## What you need

The rejection SMS, screenshot or status text, plus the claim form type (19, 31, 10C) if known.

## Steps

1. Read the message and pull out the stated reason, claim ID and date.
2. Match the reason to the EPFO FAQ on https://www.epfo.gov.in/. Common groups are name or date of birth mismatch with Aadhaar, bank detail mismatch, KYC not approved, and employer-side issues such as missing exit date. Use only reasons the message or FAQ states.
3. Tell the user which record to fix and the skill to use: `in-pf-kyc-update` for name, DOB or bank, or the employer for the exit date.
4. If the reason is unclear or not listed, say so and suggest `in-pf-grievance-draft`.
5. Say that rejected claims can often be filed again after the fix; ask the user to confirm on the portal.

## Privacy

Do not keep claim IDs, UAN or bank numbers after the answer. Never store full Aadhaar, PAN, UAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, key fact first. Give the reason in plain words first, then the fix, then the new claim step.

## Sources

https://www.epfo.gov.in/
https://www.tribuneindia.com/news/business/epf-claim-rejections-leave-millions-in-limbo-kustodian-helps-recover-stuck-funds/
