---
name: in-psc-notification-alert
description: Match Kerala PSC notifications to a user's qualification and give last dates (PSC notification, degree level exam, category number, last date)
homepage: https://www.keralapsc.gov.in/notifications
metadata: {"openclaw": {"emoji": "🔔"}, "india": {"area": "state-kerala", "access": "document", "languages": ["ml"], "users": ["job seekers", "students"], "evidence": "https://www.keralapsc.gov.in", "checked": "2026-12-19"}}
---

# Kerala PSC notification check

## When to use

- "PSC notification new?"
- "Degree level exam kalanderund?"
- "Mere liye koi PSC notification hai?"

## What you need

The user's qualification, age and category, and any notification PDF or text they send. Ask for these if missing.

## Steps

1. Read the notification the user sent, or open https://www.keralapsc.gov.in/notifications with web_fetch and read the latest ones.
2. For each notification note: post, category number, qualification, age limit and last date to apply.
3. Match against the user's qualification and age. Say plainly which ones fit and which do not.
4. If the page is down or changed, tell the user to check https://www.keralapsc.gov.in. Do not guess dates.
5. Offer a reminder two days before the last date; create it only after the user says yes.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in Malayalam or the user's language. First line: matching posts and the nearest last date. Then one line per post.

## Sources

https://www.keralapsc.gov.in/notifications
https://www.keralapsc.gov.in
