---
name: in-rbi-loan-complaint
description: Draft a complaint and file it on the RBI CMS portal after a bank or NBFC fails to resolve a loan complaint in 30 days (RBI complaint, CMS, ombudsman, shikayat)
homepage: https://cms.rbi.org.in
metadata:
  {
    "openclaw": { "emoji": "📝", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "credit-insurance",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://cms.rbi.org.in",
        "checked": "2026-12-19",
      },
  }
---

# File loan complaint with RBI

## When to use

- "bank complaint nahi sun raha, RBI me kaise shikayat kare?"
- "How do I file a complaint with the RBI about my loan?"
- "Bank ne 30 din me jawab nahi diya"

## What you need

The bank or lender name, what went wrong, dates, the original complaint number and reply, and any documents.
For filing: the user logged in on cms.rbi.org.in.

## Steps

1. Check the first step: the user must have complained to the bank or lender, and the bank rejected it or did not answer within 30 days. If not, tell the user to complain to the lender first and keep the acknowledgement.
2. Ask for the complaint number, date, the bank's reply (if any) and supporting documents.
3. Draft the complaint in short numbered facts: who, what, when, amount, what was asked, what reply came, and the relief wanted.
4. Open https://cms.rbi.org.in in the OpenClaw browser. The portal sits behind a human-check captcha; ask the user to solve it.
5. Select the complaint category and the regulated entity, and paste the drafted text in the fields.
6. Attach documents the user approves and show the full form for approval (see Approval).
7. After submission, ask the user to note the complaint number from the portal.
8. If a page has changed, a captcha cannot be solved by the user, or the portal is down, say so, give the official link, and suggest trying again later or calling the lender or insurer.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep loan account, Aadhaar or PAN numbers; show only the last four digits.

## Reply

Answer in the user's language, short, with the key fact first, then the next action.
Say clearly what comes from the document or portal and what is general guidance.

## Sources

https://cms.rbi.org.in
