---
name: in-court-case-status
description: Check a district court or Rajasthan High Court case status by CNR number on eCourts and the High Court site (mere case ki date, CNR, next hearing).
homepage: https://ecourts.gov.in
metadata:
  {
    "openclaw": { "emoji": "⚖️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["litigants"],
        "evidence": "https://hcraj.nic.in",
        "checked": "2026-12-19",
      },
  }
---

# Court case status in Rajasthan

## When to use

- "mere case ki date"
- "Mere case ki date kab hai?"
- "Check my case status with this CNR number."

## What you need

The CNR number, or the case type, number, year and court. If the user has only a case number, ask the court name too.

## Steps

Use the OpenClaw browser on the user's own machine. If browser.enabled is off, say so and give the steps below as a guide instead.

1. Open https://ecourts.gov.in for district courts, or https://hcraj.nic.in for the Rajasthan High Court, and find the case status search.
2. Enter the CNR number, or pick state, district, court and the case type, number and year. Ask the user to type the captcha.
3. Read the case status page: stage, next hearing date, last order and the parties. Give the next date first.
4. Explain terms in plain words but give no legal advice; for decisions, point the user to their lawyer.
5. If the site is down, the CNR is not found or the page has changed, check the number with the user and give the links to try later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not store CNR numbers or party names after answering. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language (Hindi, Hinglish or English), short.
First line: the key fact (status, amount, date or yes/no).
Then the next action and the official link to check.

## Sources

https://ecourts.gov.in
https://hcraj.nic.in
