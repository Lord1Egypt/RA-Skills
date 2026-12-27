---
name: in-income-certificate
description: File a Kerala income certificate application on e-District and check required documents and fee (income certificate, village office)
homepage: https://edistrict.kerala.gov.in
metadata:
  {
    "openclaw": {"emoji": "💼", "requires": {"config": ["browser.enabled"]}},
    "india":
      {
        "area": "state-kerala",
        "access": "browser_login",
        "languages": ["ml", "en"],
        "users": ["farmers", "parents", "salaried", "students"],
        "evidence": "https://www.deccanchronicle.com/nation/in-other-news/250516/e-district-kerala-hits-3-crore-transaction-mark.html",
        "checked": "2026-12-19",
      },
  }
---

# Apply for income certificate

## When to use

- "Income certificate engane apply cheyyum?"
- "I need an income certificate for scholarship"
- "വരുമാന സർട്ടിഫിക്കറ്റിന് അപേക്ഷിക്കണം"

## What you need

The applicant's details, annual income and its proof, purpose of the certificate, and the user's mobile for the e-District OTP.

## Steps

1. Open https://edistrict.kerala.gov.in/generalService.htm?event=services and find the Income Certificate service. Read its required documents and fee as the page shows; do not use remembered figures.
2. Ask the user for the purpose (for example scholarship) and the income to be declared.
3. Open https://edistrict.kerala.gov.in in the OpenClaw browser. The user logs in with the mobile OTP themselves.
4. Start the Income Certificate application. Fill each field only from what the user told you or their documents.
5. Check the documents are ready as files to upload. If any are missing, stop and tell the user what to get.
6. Show every field and the fee from the page, and follow the Approval section before submitting. The user pays any fee themselves.
7. After submission give the application number, and offer `in-edistrict-application-status`.
8. If the page shows a captcha or asks for an OTP, stop and ask the user to type it in the browser themselves or send it in chat for this one use. If the site is down, slow or its pages look different from these steps, tell the user, give the linked page, and suggest trying again later. Do not guess page names or fields.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar numbers; show the last four digits only. Do not keep income proofs after the task. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: what is ready and what is missing. Then the fee from the page and the application number once submitted.

## Sources

https://edistrict.kerala.gov.in
https://edistrict.kerala.gov.in/generalService.htm?event=services
