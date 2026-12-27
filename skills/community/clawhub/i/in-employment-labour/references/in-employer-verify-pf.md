---
name: in-employer-verify-pf
description: Check if an employer is PF-registered using the public EPFO establishment search (EPFO, PF registered, establishment code, ECR).
homepage: https://unifiedportal-emp.epfindia.gov.in/publicPortal/no-auth/misReport/home/loadEstSearchHome
metadata:
  {
    "openclaw": { "emoji": "🔎", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "employment-labour",
        "access": "browser_login",
        "languages": ["en", "hi"],
        "users": ["jobseekers", "salaried"],
        "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2136592",
        "checked": "2026-12-19",
      },
  }
---

# Verify employer is PF-registered

## When to use

- "kya meri company PF me registered hai"
- "Is this company registered with EPFO?"
- "Company ka PF establishment code check karo"

## What you need

The company's name and city, or its establishment code if on a payslip.
The browser must be enabled; the page needs a captcha typed by the user.

## Steps

1. Open https://unifiedportal-emp.epfindia.gov.in/publicPortal/no-auth/misReport/home/loadEstSearchHome . No login is needed.
2. Enter the company name or code in the search form, using whichever fields the page offers.
3. The page has a captcha. Ask the user to type it. Do not try to solve it.
4. Read the results: establishment name, code and any filing status shown. Match the name and city carefully; similar names are common.
5. If there is no match, say the search did not find it, which may be a spelling issue, and do not say the employer is unregistered. Suggest asking the employer for the PF code and the ECR filing proof.
6. If the page does not load or times out, say so, do not guess, and ask the user to try again later or open the linked official page.
7. If the page looks different from these steps, tell the user what you see, follow the on-screen labels, and do not click a button you cannot read.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back. Do not keep the UAN or payslip details.

## Reply

Answer in the user's language.
First line: found or not found, with name and code.
Then what the page shows about filing and what to ask the employer.

## Sources

https://unifiedportal-emp.epfindia.gov.in/publicPortal/no-auth/misReport/home/loadEstSearchHome
https://pib.gov.in/PressReleasePage.aspx?PRID=2136592
