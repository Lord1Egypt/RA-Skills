---
name: in-shala-darpan
description: Find school, TC, student and teacher details on Rajasthan Shala Darpan (TC kaise milega, school info, student detail, Shala Darpan)
homepage: https://rajshaladarpan.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🏫", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["parents", "students"],
        "evidence": "https://rajshaladarpan.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Shala Darpan school and student info

## When to use

- "TC kaise milega?"
- "Is school ki jankari Shala Darpan par dikhao"
- "How do I check my child's school details on Shala Darpan?"

## What you need

The school name or code, the district, and the student's details for TC or student detail.
The user logs in themselves where the page asks.

## Steps

1. Open https://rajshaladarpan.rajasthan.gov.in in the OpenClaw browser.
2. For school information: use the school search on the page with the district and school name or code and read the details shown.
3. For a TC (transfer certificate): read the page for the process and say which role issues it (the school); tell the user to ask the school and what documents to carry. If the page has a TC option, describe it as printed.
4. For student details: ask the user to log in or use the option the page provides, and read only what is shown for that student.
5. If the page asks for a captcha or OTP, the user types it.
6. If the page is down, shows a maintenance notice or loads blank, stop, tell the user, and suggest trying again later; do not retry in a loop.
7. If the page layout or menu names differ from these steps, say so, use the closest matching link on the official page, and do not guess at fields you cannot see.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the student's name, date of birth, Aadhaar or Samagra-style ID after the answer.

## Reply

Answer in the user's language, short.
First line: the answer or the route to get it. Then who to contact and what to carry.

## Sources

https://rajshaladarpan.rajasthan.gov.in
