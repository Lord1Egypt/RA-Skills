---
name: in-aadhaar-dbt-seeding
description: Check if your bank account is Aadhaar-seeded and DBT-enabled so scholarship money can arrive (NPCI mapper, DBT, NSP, scholarship not received).
homepage: https://resident.uidai.gov.in/bank-mapper
metadata:
  {
    "openclaw": { "emoji": "🏦", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "higher-education",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["rural", "students"],
        "evidence": "https://scholarships.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Aadhaar bank seeding for scholarship

## When to use

- "Scholarship paisa nahi aaya, DBT active hai?"
- "Is my bank account linked to Aadhaar for DBT?"
- "NPCI mapper mein mera bank kaun sa dikh raha hai?"

## What you need

The user logged in to the UIDAI bank mapper page on their own machine with their Aadhaar and OTP, and the name of the bank where the scholarship should arrive. If they have a scholarship rejection or pending message, ask for its text.

## Steps

1. Explain first: an Aadhaar-linked account (seeded) and a DBT-enabled account are not always the same. The NPCI mapper shows which one bank is currently receiving DBT credits.
2. Open https://resident.uidai.gov.in/bank-mapper in the OpenClaw browser.
3. Ask the user to enter the Aadhaar number and the captcha, then to type the OTP sent to the linked mobile themselves.
4. Read the status the page shows: the bank name and whether the link is active, and the date shown if any.
5. Compare the bank with the account in the scholarship application. If they differ, tell the user to ask the branch to seed the correct account with Aadhaar and give consent for DBT.
6. If the user is waiting on a scholarship, send them to https://scholarships.gov.in/ to check the application status there. Do not state a payment date.
7. If a captcha or OTP appears, stop and ask the user to type it in the browser themselves. Do not solve or bypass it.
8. If the site is down, slow or shows an error, say so, try at most twice more, and suggest the user try later.
9. If the page looks different from these steps, describe what you see and point the user to the linked official page. Do not guess field names.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep the Aadhaar number or the OTP. Show only the last four digits of the Aadhaar or account back.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. Name the official page the answer came from.

## Sources

https://resident.uidai.gov.in/bank-mapper
https://scholarships.gov.in/
