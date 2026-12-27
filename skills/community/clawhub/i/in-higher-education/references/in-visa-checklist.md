---
name: in-visa-checklist
description: Give a country-wise student visa checklist with financial proof and appointment steps from official pages (F1, UK student visa, Australia).
homepage: https://travel.state.gov/
metadata:
  {
    "openclaw": { "emoji": "🛂", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "higher-education",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["students", "parents"],
        "evidence": "https://www.mea.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Student visa checklist and status

## When to use

- "F1 visa interview ke liye kya documents?"
- "UK student visa ke liye documents list do"
- "What proof of funds is needed for an Australian student visa?"

## What you need

Country, course and university, intake, and the stage (before applying, appointment, interview). The user handles logins and payments.

## Steps

1. Open the official page: https://travel.state.gov/ for the USA, https://www.gov.uk/student-visa for the UK, https://immi.homeaffairs.gov.au/ for Australia.
2. Read the current document list, financial proof rules, fee and appointment steps from the page. Quote them and never from memory.
3. Make a checklist: passport, admission letter, funds proof, test scores, photos, and country-specific forms. Mark each as have or needed.
4. For the appointment, link the official booking page and explain the steps; the user books and pays themselves. If a captcha or OTP appears, ask the user to type it themselves.
5. There is no personal data API, so you cannot check a visa status. Tell the user to use the official status page for the country.
6. Warn about agents who promise a visa and sites that look like the official ones.
7. If the page is down, slow or looks different from these steps, say so, do not guess, and point the user to the linked official page to check later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep passport numbers, bank statements or visa application IDs.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short, with the key fact first, then the next action.
First line: the stage the user is at and the next document or step. Then the checklist. End with what to confirm on the official page.

## Sources

https://www.mea.gov.in/
https://travel.state.gov/
https://www.gov.uk/student-visa
https://immi.homeaffairs.gov.au/
