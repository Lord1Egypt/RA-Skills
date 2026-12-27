---
name: in-rpsc-notifications
description: Find new RPSC vacancies, exam dates and admit card notices on the Rajasthan Public Service Commission site (RPSC vacancy, RAS exam date, admit card)
homepage: https://rpsc.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "📢", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["job seekers", "students"],
        "evidence": "https://rpsc.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# RPSC vacancy and exam alerts

## When to use

- "RPSC me naya vacancy kya aaya hai?"
- "RAS exam date kya hai?"
- "Is there a new RPSC notification for my post?"

## What you need

The post or exam name, and the user's education and category.
If the user wants regular alerts, ask how often to check.

## Steps

1. Open https://rpsc.rajasthan.gov.in in the OpenClaw browser and read the latest notices, advertisements and exam schedule sections.
2. Match items to the user's post or education. List each as title, date posted and last date, as printed.
3. For an exam date, read the schedule notice and quote the date only if the page states it.
4. For an admit card, tell the user which link the page gives for it; the user logs in and types any captcha.
5. If the user wants alerts, offer to check again at a time they pick; set it only after they say yes.
6. If the page is down, shows a maintenance notice or loads blank, stop, tell the user, and suggest trying again later; do not retry in a loop.
7. If the page layout or menu names differ from these steps, say so, use the closest matching link on the official page, and do not guess at fields you cannot see.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep Aadhaar, PAN, bank account, ID or phone numbers from the chat; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: what is new for the user, or that nothing new matches. Then the last dates and the link.

## Sources

https://rpsc.rajasthan.gov.in
