---
name: in-esic-card
description: Find or download your ESIC e-Pehchan card and IP number from the ESIC employee portal with your login (ESIC card, IP number, e-Pehchan).
homepage: https://www.esic.in/
metadata:
  {
    "openclaw": { "emoji": "💳", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "employment-labour",
        "access": "browser_login",
        "languages": ["hi"],
        "users": ["factory", "workers"],
        "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2202402",
        "checked": "2026-12-19",
      },
  }
---

# ESIC card / IP number lookup

## When to use

- "ESIC card kaise nikale"
- "Download my ESIC e-Pehchan card"
- "Mera ESIC IP number kya hai"

## What you need

The user's IP number or registered mobile for the OTP, and the browser enabled.
A payslip or joining letter helps if the number is unknown.

## Steps

1. Open https://www.esic.in/ and go to the employee portal login. The older /ESICInsurancePortal/ path returns 404, so do not use it.
2. Ask the user to log in. If a captcha or OTP appears, ask the user to type it themselves, or to send it in chat for this one use.
3. Find the e-Pehchan or card section and read the IP number and card status. Download the card if the page offers it.
4. If the user has no login, explain how to register or recover it from the page, or to ask the employer or the ESIC branch.
5. Tell the user where the file is saved and read back only the last four digits of the IP number.
6. If the page does not load or times out, say so, do not guess, and ask the user to try again later or open the linked official page.
7. If the page looks different from these steps, tell the user what you see, follow the on-screen labels, and do not click a button you cannot read.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back. Do not keep the IP number, login details or OTP.

## Reply

Answer in the user's language.
First line: card found and downloaded, or why not.
Then the next action.

## Sources

https://www.esic.in/
https://pib.gov.in/PressReleasePage.aspx?PRID=2202402
