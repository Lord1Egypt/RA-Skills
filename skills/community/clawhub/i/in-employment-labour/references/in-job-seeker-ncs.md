---
name: in-job-seeker-ncs
description: Find government-portal job openings on the National Career Service using the user's login (NCS jobs, job chahiye, rozgar, sarkari naukri).
homepage: https://www.ncs.gov.in/
metadata:
  {
    "openclaw": {
      "emoji": "💼",
      "requires": {
        "config": [
          "browser.enabled"
        ]
      }
    },
    "india": {
      "area": "employment-labour",
      "access": "browser_login",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "workers",
        "youth"
      ],
      "evidence": "https://labour.gov.in/",
      "checked": "2026-12-19"
    }
  }
---

# Find jobs on NCS

## When to use

- "job chahiye, 10th pass, Lucknow"
- "NCS portal par job dhundo"
- "Find data entry jobs near me on NCS"

## What you need

The user's NCS login, their preferred job type, location and education. Ask for any that are missing.

## Steps

1. Open https://www.ncs.gov.in/ in the OpenClaw browser. Open the page in the OpenClaw browser and ask the user to log in themselves; if a captcha or OTP appears, ask the user to type it. Never ask for or store the password.
2. Use the job search on the portal with the user's keyword, location and education. The portal has no open API, so work through the page.
3. For each result note title, employer, location, salary if shown and last date. Show up to five.
4. If the user wants to apply, open the job, show what the application will send and wait for the user's yes before pressing apply.
5. If the search returns nothing, widen the location or keyword and ask the user first. If the portal is down, shows an error or has changed, tell the user, do not guess, and ask them to try later or use the official page linked below.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the user's resume, phone number or Aadhaar in memory. Never store full Aadhaar, PAN, UAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short, key fact first. List the best matches first with last date, then ask which to apply to.

## Sources

https://www.ncs.gov.in/
https://labour.gov.in/
