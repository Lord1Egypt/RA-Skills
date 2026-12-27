---
name: in-ssc-bank-rrb-alerts
description: Track SSC, IBPS, SBI and RRB exam form dates, admit card and result notices (SSC CGL, CHSL, IBPS PO, RRB NTPC, admit card).
homepage: https://www.ibps.in/
metadata:
  {
    "openclaw": { "emoji": "🔔", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "higher-education",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["aspirants", "rural youth"],
        "evidence": "https://ssc.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# SSC, IBPS, RRB exam alerts

## When to use

- "SSC CGL ka admit card aaya?"
- "IBPS PO ka form kab khulega?"
- "Is the RRB NTPC result out?"

## What you need

The exam name and year, and the stage the user wants to know about (notification, form, admit card, result).

## Steps

1. Pick the right official site: https://ssc.gov.in/ for SSC, https://www.ibps.in/ for IBPS, https://indianrailways.gov.in/ for the railway recruitment links.
2. Open the site's latest notices or notifications section and find the entries for the exam.
3. Read: notification date, application dates, exam date, and whether the admit card or result is out. Quote dates exactly as shown.
4. If the notice is a PDF, read it and pull out the dates and age or qualification lines the user asked about.
5. If nothing new is posted, say "not announced on the official page yet" and link the page. Do not rely on news sites for dates.
6. For SBI or other banks, tell the user to check the bank's own careers page; link it only if the user gives it.
7. If the page is down, slow or looks different from these steps, say so, do not guess, and point the user to the linked official page to check later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short, with the key fact first, then the next action.
First line: the latest official status for the stage asked (out, not out, date). Then the next date to watch. Mention which page you read.

## Sources

https://ssc.gov.in/
https://www.ibps.in/
https://indianrailways.gov.in/
