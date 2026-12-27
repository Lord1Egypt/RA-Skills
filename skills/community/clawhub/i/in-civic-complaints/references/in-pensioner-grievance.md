---
name: in-pensioner-grievance
description: Draft and track a pension grievance for central govt or EPFO pensioners on CPGRAMS and EPFiGMS (pension nahi mili, arrears, EPS, PPO).
homepage: https://pgportal.gov.in/
metadata:
  {
    "openclaw": { "emoji": "👴", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "civic-complaints",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "pensioners"],
        "evidence": "https://www.drishtiias.com/daily-updates/daily-news-analysis/centralised-public-grievance-redress-and-monitoring-system-cpgrams/print_manually",
        "checked": "2026-12-19",
      },
  }
---

# Pension grievance helper

## When to use

- "EPFO pension nahi mili, shikayat karo"
- "Central govt pension arrears complaint"
- "My EPS pension stopped, how do I complain?"

## What you need

Which pension it is (central government or EPFO/EPS), the pension payment order or PF/PPO details the user is comfortable sharing, what went wrong and since when. Ask for any missing item.

## Steps

1. Decide the route: central government pension goes to the pension category on https://pgportal.gov.in/ ; EPFO pension goes to https://epfigms.gov.in/ . Do not use the old pgportal /Pensioner link, it is dead.
2. Draft the grievance: pensioner name, PPO or pension number (last four digits shown back), the office that pays, the problem, the dates of missed payments, and the relief asked.
3. Open the chosen portal in the OpenClaw browser and ask the user to sign in. Open the page in the OpenClaw browser. The user signs in themselves. If a captcha or OTP appears, stop and ask the user to enter it, or to send the OTP in chat for this one use. If the site is down, shows a maintenance notice, or the page layout differs from these steps, tell the user, give the official link, and ask them to try later. Do not guess fields.
4. Fill the grievance form with the approved draft, pick the pension category or the matching EPFiGMS category, and attach only files the user sends.
5. After filing, note the registration number the portal shows and use it later to check status on the same portal.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Keep nothing from the user's documents after the task unless they ask.

## Reply

Reply in the user's language, short. Put the key fact first (status, reply, or what to file), then the next action.

## Sources

https://pgportal.gov.in/
https://epfigms.gov.in/
