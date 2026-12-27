---
name: in-sakala-service-timeline-check
description: Check if a Karnataka service is overdue under Sakala and what the user can do about it (Sakala, time-bound services, Seva Sindhu).
homepage: https://sakala.kar.nic.in/
metadata:
  {
    "openclaw": { "emoji": "⏱️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-karnataka",
        "access": "browser_login",
        "languages": ["kn", "en"],
        "users": ["everyone"],
        "evidence": "https://www.deccanherald.com/india/karnataka/number-of-requests-for-services-on-seva-sindhu-portal-increasing-1125995.html",
        "checked": "2026-12-19",
      },
  }
---

# Check Sakala service timeline

## When to use

- "Sakala yaake late"
- "Sakala complaint"
- "Mera certificate Sakala time se late hai kya?"

## What you need

The service name, the acknowledgement number and the date applied. If the user has no acknowledgement number, ask for the SMS or receipt.

## Steps

1. Open https://sakala.kar.nic.in/ in the OpenClaw browser (no API). Find the service in the list and read its stated time limit and the officer to complain to.
2. Compare the date applied with today and give the days passed against the stated limit. If the user's application is on Seva Sindhu, offer `in-track-seva-sindhu-application` to read its status.
3. If overdue, read from the Sakala page the steps to complain or claim compensation and relay them. Do not state a compensation amount unless the page shows it.
4. If a captcha appears, ask the user to type it. If the site is down or the service is not listed, say so and tell the user to check the linked page or the Seva Sindhu page for the service.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Keep only the service name and date if the user wants a reminder.

## Reply

Answer in the user's language (Kannada, Hindi or English).
First line: the key fact (status, amount, due date or the answer).
Then the next action for the user, in short lines.

## Sources

https://sakala.kar.nic.in/
