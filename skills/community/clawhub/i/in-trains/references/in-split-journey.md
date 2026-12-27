---
name: in-split-journey
description: Find confirmed seats by splitting a journey at an intermediate station and checking each leg on IRCTC (break journey, split ticket, waitlist).
homepage: https://www.irctc.co.in/nget/train-search
metadata:
  {
    "openclaw": { "emoji": "✂️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "trains",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["students", "workers"],
        "evidence": "https://www.business-standard.com/amp/india-news/irctc-tatkal-ticketing-error-indian-railways-agents-125060200354_1.html",
        "checked": "2026-12-19",
      },
  }
---

# Split a journey to get a seat

## When to use

- "Delhi Guwahati ke liye seat nahi, break journey try karo"
- "Can I split my trip to get a confirmed berth?"
- "Direct ticket WL hai, beech me tod ke dekho"

## What you need

From, to, date, class, quota and the train, if known.

## Steps

1. Open https://www.irctc.co.in/nget/train-search in the user's browser and check the direct journey first.
2. Get the train's stops (use `in-train-schedule-route`) and pick two or three big intermediate stations.
3. For each split, check both legs on the same train and date: first leg from to station, second leg station to destination. Read the status of each.
4. Present only splits where both legs are available, noting that the passenger must change coach or berth, and that the second leg is a separate ticket, so a delay or missed connection on the first leg is not covered.
5. Tell the user it is the passenger's call; do not book anything. If a captcha appears, show it to the user and ask them to type the answer or send it in chat; never try to bypass it. If the page is down, times out or has changed so the fields are not where this skill says, say so, do not guess, and give the link so the user can check it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.
Do not keep passwords, OTPs or captcha answers.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. Best split first, with both legs' status, then the catch.

## Sources

https://www.irctc.co.in/nget/train-search
https://www.irctc.co.in
https://www.business-standard.com/amp/india-news/irctc-tatkal-ticketing-error-indian-railways-agents-125060200354_1.html
