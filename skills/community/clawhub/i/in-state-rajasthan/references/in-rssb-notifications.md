---
name: in-rssb-notifications
description: Find Rajasthan Staff Selection Board notices for patwari, constable, VDO and other posts, with admit card links (RSSB bharti, patwari, admit card)
homepage: https://rssb.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🔔", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["job seekers"],
        "evidence": "https://rssb.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# RSSB recruitment alerts

## When to use

- "patwari bharti kab aayegi?"
- "RSSB admit card kaise nikalen?"
- "Any new RSSB vacancy for graduates?"

## What you need

The post name, the user's education and category.
Ask if they want a one-time check or regular checks.

## Steps

1. Open https://rssb.rajasthan.gov.in in the OpenClaw browser and read the latest notices, advertisements and exam schedule sections.
2. Match items to the user's post. List each as title, date posted and last date, as printed.
3. For a post not advertised yet, say that no notice was found and the user should check the page again.
4. For an admit card, tell the user the link the page gives; the user logs in and types any captcha.
5. If the user wants alerts, offer to check again at a time they pick; set it only after they say yes.
6. If the page is down, shows a maintenance notice or loads blank, stop, tell the user, and suggest trying again later; do not retry in a loop.
7. If the page layout or menu names differ from these steps, say so, use the closest matching link on the official page, and do not guess at fields you cannot see.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep Aadhaar, PAN, bank account, ID or phone numbers from the chat; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: what is new for the user or that nothing matches. Then dates and the link.

## Sources

https://rssb.rajasthan.gov.in
