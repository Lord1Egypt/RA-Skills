---
name: in-postal-life-insurance
description: Check Post Office Life Insurance PLI or RPLI policy status and maturity from the India Post PLI portal (PLI, RPLI, post office policy, bonus)
homepage: https://pli.indiapost.gov.in
metadata:
  {
    "openclaw": { "emoji": "📮", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "credit-insurance",
        "access": "browser_login",
        "languages": ["hi"],
        "users": ["govt employees", "rural"],
        "evidence": "https://pli.indiapost.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Post office insurance check

## When to use

- "post office ki policy ka paisa"
- "Check my PLI policy status"
- "RPLI policy maturity kab hai?"

## What you need

The policy number and the user's login on the PLI portal.
A premium receipt or policy bond if the user cannot log in.

## Steps

1. Open https://pli.indiapost.gov.in in the OpenClaw browser.
2. Ask the user to log in themselves with their own credentials; the user types any OTP or captcha.
3. Find the policy by number in the policy list.
4. Read: policy status, sum assured, premium due date, paid-to date, and loan or maturity details if shown.
5. If a premium is overdue, say so and tell the user to pay through the portal or post office, not through the assistant.
6. If login fails or the page is down, ask for a photo of the policy bond or receipt and read from that, or tell the user to visit the post office.
7. If a page has changed, a captcha cannot be solved by the user, or the portal is down, say so, give the official link, and suggest trying again later or calling the lender or insurer.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Show only the last four digits of the policy number.

## Reply

Answer in the user's language, short, with the key fact first, then the next action.
Say clearly what comes from the document or portal and what is general guidance.

## Sources

https://pli.indiapost.gov.in
