---
name: in-rti-draft
description: Turn a question into a precise RTI application with the right authority, PIO and sub-questions, then file it (RTI, rtionline, PIO, jaankari).
homepage: https://rtionline.gov.in/
metadata:
  {
    "openclaw": { "emoji": "✍️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "civic-complaints",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["activists", "everyone", "journalists", "students"],
        "evidence": "https://theprint.in/india/rejection-rate-of-rti-applications-came-down-to-3-26-per-cent-in-2024-25-centre-in-rajya-sabha/2886538",
        "checked": "2026-12-19",
      },
  }
---

# Draft an RTI application

## When to use

- "Mere road ke tender ki jaankari RTI se maango"
- "Draft RTI for school admission rejection"
- "RTI kaise likhein?"

## What you need

What the user wants to know, the department or office, the period, and any file or order numbers. Ask for any missing item.

## Steps

1. Find the authority. Central bodies use https://rtionline.gov.in/ ; state bodies use their own portals, for example https://rtionline.maharashtra.gov.in/ . If unsure, use the `in-rti-which-authority` skill.
2. Write 3 to 6 numbered questions. Each asks for one record or fact, with dates, and no opinions or why-questions. Add a line asking for certified copies where needed.
3. Show the draft to the user. Drafting needs no portal access.
4. To file, open the portal in the OpenClaw browser and ask the user to sign in. The central fee is Rs 10 with online payment; the user pays themselves. Open the page in the OpenClaw browser. The user signs in themselves. If a captcha or OTP appears, stop and ask the user to enter it, or to send the OTP in chat for this one use. If the site is down, shows a maintenance notice, or the page layout differs from these steps, tell the user, give the official link, and ask them to try later. Do not guess fields.
5. Paste the approved text, pick the authority, submit after approval, and read out the registration number.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Keep nothing from the user's documents after the task unless they ask.

## Reply

Reply in the user's language, short. Put the key fact first (status, reply, or what to file), then the next action.

## Sources

https://rtionline.gov.in/
https://rtionline.maharashtra.gov.in/
