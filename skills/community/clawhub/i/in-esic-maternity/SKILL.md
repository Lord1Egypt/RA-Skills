---
name: in-esic-maternity
description: Check eligibility and the steps for the ESIC maternity cash benefit on the employee portal (ESIC maternity benefit, maternity leave, ESI).
homepage: https://www.esic.in/
metadata:
  {
    "openclaw": { "emoji": "🤰", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "employment-labour",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["women", "workers"],
        "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2202402",
        "checked": "2026-12-19",
      },
  }
---

# ESIC maternity benefit claim

## When to use

- "ESIC maternity benefit"
- "ESIC se maternity ka paisa kaise milega"
- "Am I eligible for ESIC maternity benefit?"

## What you need

The user's IP number, expected or actual delivery date, and the browser enabled.
A doctor's certificate or hospital papers if the portal asks.

## Steps

1. Read the rules at https://esic.gov.in/maternity-benefits : eligibility, days of contribution and documents. Quote them as written.
2. Compare the user's contribution record and delivery date with those rules. If unsure, say to check with the ESIC branch.
3. Open https://www.esic.in/ and go to the employee portal. The older /ESICInsurancePortal/ path returns 404.
4. Ask the user to log in. If a captcha or OTP appears, ask the user to type it themselves, or to send it in chat for this one use.
5. Find the maternity claim section. Fill it from the user's documents. Show each value first.
6. Before submit, show the full form and wait for the user's yes. Afterwards note the claim number and status.
7. If the page does not load or times out, say so, do not guess, and ask the user to try again later or open the linked official page.
8. If the page looks different from these steps, tell the user what you see, follow the on-screen labels, and do not click a button you cannot read.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back. Do not keep IP numbers, medical papers, login or OTP.

## Reply

Answer in the user's language.
First line: eligible, not eligible or check needed.
Then the next step.

## Sources

https://esic.gov.in/maternity-benefits
https://www.esic.in/
https://pib.gov.in/PressReleasePage.aspx?PRID=2202402
