---
name: in-community-caste-certificate
description: Prepare a Kerala community (caste) certificate application, including SC, ST, OBC and non-creamy layer (e-District Kerala)
homepage: https://edistrict.kerala.gov.in
metadata:
  {
    "openclaw": {"emoji": "📜", "requires": {"config": ["browser.enabled"]}},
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

# Apply for caste/community certificate

## When to use

- "Community certificate apply"
- "OBC non creamy layer certificate Kerala"
- "കമ്മ്യൂണിറ്റി സർട്ടിഫിക്കറ്റിന് അപേക്ഷിക്കണം"

## What you need

The certificate type (community, SC/ST/OBC, non-creamy layer), the applicant's details and documents, and the user's mobile for the e-District OTP.

## Steps

1. Open https://edistrict.kerala.gov.in/generalService.htm?event=services and find the matching service. Read its description and required documents as the page shows them.
2. Ask the user which variant they need and why (scholarship, admission, job); the form depends on it.
3. Open https://edistrict.kerala.gov.in in the OpenClaw browser. The user logs in with their mobile OTP themselves.
4. Start the application for the chosen service. Fill each field only from what the user told you or their documents; ask for anything missing.
5. List the documents to upload, as the form asks, and confirm the user has them as PDF or image files.
6. Show every entered field and the file names to the user and follow the Approval section before submitting. If a fee or payment is shown, tell the user the amount from the page; the user pays themselves.
7. After submission, give the application number from the page and offer the `in-edistrict-application-status` skill for tracking.
8. If the page shows a captcha or asks for an OTP, stop and ask the user to type it in the browser themselves or send it in chat for this one use. If the site is down, slow or its pages look different from these steps, tell the user, give the linked page, and suggest trying again later. Do not guess page names or fields.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Keep only the application number if the user agrees. Never store full Aadhaar numbers; show the last four digits only. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: what is ready and what is still needed. Then the application number once submitted, then the next action.

## Sources

https://edistrict.kerala.gov.in
https://edistrict.kerala.gov.in/generalService.htm?event=services
