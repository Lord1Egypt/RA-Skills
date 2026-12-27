---
name: in-find-lost-policy
description: Trace life and health insurance policies and unclaimed amounts of yourself or a deceased relative (lost policy, Bima Bharosa, e-insurance account)
homepage: https://bimabharosa.irdai.gov.in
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
      "area": "credit-insurance",
      "access": "browser_login",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "families"
      ],
      "evidence": "https://irdai.gov.in/annual-reports",
      "checked": "2026-12-19"
    }
  }
---

# Find policies and unclaimed amounts of self or deceased relative

## When to use

- "Mere pita ki sabhi policy kaise dhundhe?"
- "How do I find all insurance policies of my late mother?"
- "Policy ka unclaimed amount check karna hai"

## What you need

The person's full name, date of birth, and PAN or Aadhaar only if the user chooses to enter it on the site themselves.
Also ask for any bank statements, emails or SMS that show premium debits, and any e-insurance account the person had.

## Steps

1. Open https://bimabharosa.irdai.gov.in in the OpenClaw browser. It has an Unclaimed Amount lookup, per the catalog; the user logs in or registers themselves.
2. Ask the user to enter the person's details on the lookup. Do not type Aadhaar or PAN yourself; the user enters them.
3. If a captcha or OTP appears, ask the user to complete it. If the page is down or changed, give the link and ask the user to check again later.
4. Record only the insurer names and the status shown for each match.
5. Search the person's bank statements, SMS and emails for debits or messages from insurers (LIC and others). List each insurer and approximate premium date.
6. Check for an insurance repository (e-insurance) account such as with NSDL or CAMS. The NSDL repository page address could not be confirmed; tell the user to search for it from the insurer's or IRDAI's site.
7. For a deceased person, list the next step per insurer: claim form, death certificate and nominee proof. Point to the insurer's own claim page; do not state fixed document lists you cannot cite.
8. If a policy is found, offer `in-explain-policy` for it, and `in-irdai-bima-bharosa` if the insurer does not respond.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account, loan account, policy or card numbers in memory or files; show only the last four digits back.
Do not save passwords, OTPs or session cookies.

## Reply

Answer in the user's language.
First line: the key fact (status, amount, deadline or verdict).
Then the details in a short list, then the next action.
If you are unsure of a fact, say so and link the official page.

## Sources

https://bimabharosa.irdai.gov.in
https://irdai.gov.in/annual-reports
