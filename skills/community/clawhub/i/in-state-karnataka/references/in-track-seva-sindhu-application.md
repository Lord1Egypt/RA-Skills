---
name: in-track-seva-sindhu-application
description: Check the status of a Seva Sindhu application from its acknowledgement number and explain the next step (Seva Sindhu, ack no, status).
homepage: https://sevasindhu.karnataka.gov.in/Sevasindhu/English
metadata:
  {
    "openclaw": { "emoji": "🔎", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-karnataka",
        "access": "browser_login",
        "languages": ["kn", "en"],
        "users": ["everyone", "rural"],
        "evidence": "https://www.deccanherald.com/india/karnataka/number-of-requests-for-services-on-seva-sindhu-portal-increasing-1125995.html",
        "checked": "2026-12-19",
      },
  }
---

# Track a Seva Sindhu application

## When to use

- "Nanna Seva Sindhu arji status yenu? ack no KA-12345"
- "Mera Seva Sindhu application kahan atka hai"
- "Check my Seva Sindhu application status"

## What you need

The acknowledgement number from the SMS or receipt. If missing, ask the user to look for the SMS or the receipt PDF.

## Steps

1. Open https://sevasindhu.karnataka.gov.in/Sevasindhu/English in the OpenClaw browser and go to the track your application status option. It is a form with a captcha; there is no documented API.
2. Enter the acknowledgement number. Ask the user to type the captcha or send it in chat for this one use.
3. Read the status, the department and the date of the last action. Explain it plainly: received, in process, approved, rejected or returned.
4. If rejected or returned, read the reason shown and tell the user what to fix. If it looks overdue, offer `in-sakala-service-timeline-check`.
5. If the site is down or the page changed, say so and give the link to try later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Keep only what the user agrees to keep, such as an acknowledgement number for a reminder.

## Reply

Answer in the user's language (Kannada, Hindi or English).
First line: the key fact (status, amount, due date or the answer).
Then the next action for the user, in short lines.

## Sources

https://sevasindhu.karnataka.gov.in/Sevasindhu/English
