---
name: in-nsp-scheme-finder
description: Find central and state scholarships you may qualify for from category, income, course and state (NSP, myScheme, OBC, SC, ST scholarship).
homepage: https://www.myscheme.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🎓", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "higher-education",
        "access": "browser_login",
        "languages": ["hi", "en", "bn", "ta", "mr"],
        "users": ["students", "parents", "rural students"],
        "evidence": "https://scholarships.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Scholarship eligibility finder

## When to use

- "Mere liye kaun si scholarship hai? OBC, income 2 lakh"
- "SC student ke liye scholarship"
- "Which scholarships can I apply for after Class 12 in Tamil Nadu?"

## What you need

Category (General, OBC, SC, ST, minority), family income per year, course and level, state of domicile, and whether the student has a disability. Ask for any that are missing.

## Steps

1. Collect the profile from the user. Do not ask for Aadhaar, bank or phone details.
2. Open the NSP home page https://scholarships.gov.in/ and read the scheme list and the scheme pages that match the course level and category.
3. Open https://www.myscheme.gov.in/ and use its filters (state, category, education, income) to find more central and state schemes.
4. For each match, read the official eligibility, income limit, documents and last date from the scheme page. Quote them as written.
5. Rank the matches: central schemes first, then state schemes. Mark clearly which ones the user qualifies for and which need a check.
6. If a page asks for login or captcha, stop there; these pages are public, so tell the user the page changed and link it. If the page is down, slow or looks different from these steps, say so, do not guess, and point the user to the linked official page to check later.
7. Offer to explain how to apply on NSP, or to check status with `in-nsp-status-check`.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short, with the key fact first, then the next action.
List the matching schemes, each with the last date as shown on the official page. End with the next step, for example "Want the document list for the first one?". If unsure about a rule, say to check the linked page.

## Sources

https://scholarships.gov.in/
https://www.myscheme.gov.in/
