---
name: in-rojgar-portal
description: Register for jobs or skill training on the Rajasthan rozgar portal and RSLDC skill centres (rojgar registration, skill training, RSLDC, job seeker)
homepage: https://rajrozgar.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "💼", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["job seekers", "youth"],
        "evidence": "https://rajrozgar.rajasthan.gov.in#unverified",
        "checked": "2026-12-19",
      },
  }
---

# Rajasthan rozgar and skill portal

## When to use

- "rojgar ke liye registration karna hai"
- "RSLDC ka skill course kaise karen?"
- "How do I register as a job seeker in Rajasthan?"

## What you need

The user's education, skills, district and their own SSO login.
Note: https://rajrozgar.rajasthan.gov.in did not respond from the checker on 2026-12-19. If it fails, say so.

## Steps

1. Try https://rajrozgar.rajasthan.gov.in in the OpenClaw browser. If it does not load, say the portal could not be reached, and use https://rsldc.rajasthan.gov.in for the skill courses.
2. If it loads, find the job seeker registration option and read the fields and documents it asks for.
3. Ask the user to log in or register and to type any OTP or captcha.
4. Fill the profile from what the user tells you: qualification, skills, district. Leave unknown fields blank.
5. For skill training, read the RSLDC page for courses and centres in the user's district and give what is printed.
6. Stop at the review page.
7. If the page is down, shows a maintenance notice or loads blank, stop, tell the user, and suggest trying again later; do not retry in a loop.
8. If the page layout or menu names differ from these steps, say so, use the closest matching link on the official page, and do not guess at fields you cannot see.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep Aadhaar, PAN, bank account, ID or phone numbers from the chat; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: the next step. Then the matching jobs or courses and the link.

## Sources

https://rajrozgar.rajasthan.gov.in
https://rsldc.rajasthan.gov.in
