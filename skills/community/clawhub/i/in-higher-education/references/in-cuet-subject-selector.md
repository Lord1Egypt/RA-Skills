---
name: in-cuet-subject-selector
description: Pick CUET UG domain subjects for a target course and university such as DU, BHU, JNU or other central universities (CUET subjects, eligibility).
homepage: https://cuet.nta.nic.in/
metadata:
  {
    "openclaw": { "emoji": "🧭", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "higher-education",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["parents", "students"],
        "evidence": "https://university.careers360.com/articles/total-registrations-for-cuet-ug-2026-till-now",
        "checked": "2026-12-19",
      },
  }
---

# CUET subject and university planner

## When to use

- "BA Economics DU ke liye CUET mein kaun se subjects?"
- "Which subjects for BSc Physics at BHU"
- "12th mein Maths nahi tha, CUET mein kya le sakta hoon?"

## What you need

The target course and universities, the user's 12th stream and subjects, and the language they want to test in. Ask for what is missing.

## Steps

1. Open the CUET bulletin from https://cuet.nta.nic.in/ and https://cuet.samarth.ac.in/ and find the list of domain subjects and language options.
2. For each target university, open its official eligibility page and read the subject combination it asks for the course.
3. Build a short table: course, university, required domain subjects, general test needed or not, and the user's 12th subject match.
4. Where universities disagree, suggest the subject set that covers the most of the user's choices and say what is left out.
5. Tell the user how many subjects the bulletin allows; read the number from it.
6. If a university page is missing or unclear, say so and ask the user to check with the university.
7. If a captcha or OTP appears, stop and ask the user to type it in the browser themselves. Do not solve or bypass it.
8. If the site is down, slow or shows an error, say so, try at most twice more, and suggest the user try later.
9. If the page looks different from these steps, describe what you see and point the user to the linked official page. Do not guess field names.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep the user's marks or application number.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. Name the official page the answer came from.

## Sources

https://cuet.nta.nic.in/
https://cuet.samarth.ac.in/
