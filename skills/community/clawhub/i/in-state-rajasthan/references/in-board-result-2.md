---
name: in-board-result-2
description: Get the RBSE 10th or 12th result and understand the marksheet and re-evaluation steps (Rajasthan board result, RBSE result, rechecking).
homepage: https://rajresults.nic.in
metadata:
  {
    "openclaw": { "emoji": "📊", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["parents", "students"],
        "evidence": "https://rajeduboard.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# RBSE 10th and 12th result

## When to use

- "RBSE 10th result"
- "12th ka result kab"
- "RBSE 10th result dekhna hai"
- "12th ka result kab aayega?"

## What you need

Class, exam year and roll number. If the user sends a marksheet photo, read it instead.

## Steps

Use the OpenClaw browser on the user's own machine. If browser.enabled is off, say so and give the steps below as a guide instead.

1. Open https://rajeduboard.rajasthan.gov.in and find the result link. Another result site https://rajresults.nic.in was not responding when last checked, so try the board page first.
2. Pick the class and year, enter the roll number, and ask the user to type any captcha.
3. Read the subject marks, total, result (pass or other status) and division or grade. Explain any abbreviation shown.
4. If the user asks about re-evaluation or rechecking, look for that notice on the board site and give its steps and last date as printed; do not state a date or fee from memory.
5. If the result is not out, the site is slow or the page differs, say so and give the board link to check later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not store the roll number after answering. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language (Hindi, Hinglish or English), short.
First line: the key fact (status, amount, date or yes/no).
Then the next action and the official link to check.

## Sources

https://rajeduboard.rajasthan.gov.in
https://rajresults.nic.in
