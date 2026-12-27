---
name: in-cpgrams-draft
description: Turn a plain problem into a CPGRAMS grievance and pick the right department (pension, passport delay, PG portal, shikayat)
homepage: https://pgportal.gov.in/
metadata:
  {
    "openclaw": { "emoji": "📨", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "civic-complaints",
        "access": "browser_login",
        "languages": ["hi", "en", "ta", "bn"],
        "users": ["elders", "low-literacy", "rural", "salaried"],
        "evidence": "https://www.drishtiias.com/daily-updates/daily-news-analysis/centralised-public-grievance-redress-and-monitoring-system-cpgrams/print_manually",
        "checked": "2026-12-19",
      },
  }
---

# Draft a CPGRAMS grievance

## When to use

- "meri pension 6 mahine se nahi aayi, CPGRAMS pe complaint likh do"
- "Draft a grievance against my passport delay"
- "Aadhaar OTP nahi aa raha, kahan shikayat karun"

## What you need

What the problem is, since when, the office or ministry involved, any reference or application number, and what the user wants done.
The user's mobile for OTP login on https://pgportal.gov.in/.

## Steps

1. Ask the missing facts in simple words, one at a time.
2. Pick the likely ministry or department and category. If unsure, say it is a guess and offer `in-cpgrams-which-dept`.
3. Write the grievance: a short subject, then facts in date order, then the relief asked. Keep it under the page's text limit shown on the form.
4. Show the draft and let the user edit it.
5. Open https://pgportal.gov.in/ in the browser. The user logs in with their mobile OTP. Fill the ministry, category and text. There is no public write API, so the browser is the only route.
6. Show the filled form and wait for approval before submitting. Give back the registration number and point to `in-cpgrams-track`.
7. If a captcha or OTP appears, stop and ask the user to type it themselves. If the page is down, has changed, or a field is missing, say so, give the link, and ask the user to check the official page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: the key fact (what is filed, the status, or what to do first).
Then the reference number or next action, for example "Want me to check the status later?".

## Sources

https://pgportal.gov.in/
https://www.drishtiias.com/daily-updates/daily-news-analysis/centralised-public-grievance-redress-and-monitoring-system-cpgrams/print_manually
