---
name: in-pg-pension-widow-old
description: Draft a complaint for a stopped or delayed old-age, widow or social pension (vridha pension, vidhwa pension, NSAP, CPGRAMS).
homepage: https://sspy-up.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🧓", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "civic-complaints",
        "access": "browser_login",
        "languages": ["hi", "or", "te"],
        "users": ["elders", "low-literacy users", "rural", "rural women", "widows", "women"],
        "evidence": "https://nsap.nic.in/",
        "checked": "2026-12-19",
      },
  }
---

# Old-age and widow pension complaint

## When to use

- "Vridha pension band ho gayi"
- "Widow pension nahi mili"
- "My old-age pension has not come for months"

## What you need

The state, the pension type (old-age or widow), the pension ID or application number if the user has it, the last month paid, and a bank passbook photo only if needed. Ask for the state first.

## Steps

1. Find the state portal. For Uttar Pradesh use https://sspy-up.gov.in/ . For other states, say you have no verified link and point to https://nsap.nic.in/ to find the state office. Do not guess a state URL.
2. Open the portal in the OpenClaw browser, ask the user to sign in, and look up the pension status by the ID or application number. Open the page in the OpenClaw browser. The user signs in themselves. If a captcha or OTP appears, stop and ask the user to enter it, or to send the OTP in chat for this one use. If the site is down, shows a maintenance notice, or the page layout differs from these steps, tell the user, give the official link, and ask them to try later. Do not guess fields.
3. Note the reason shown, such as bank link, life certificate, verification or stopped by the department.
4. Draft a short complaint in the user's language: name, pension ID, last payment month, reason shown, and the request to restart and pay arrears. Show it to the user.
5. If the state portal has no complaint option, file the same text on https://pgportal.gov.in/ (CPGRAMS) as a fallback after the user signs in.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Keep nothing from the user's documents after the task unless they ask.

## Reply

Reply in the user's language, short. Put the key fact first (status, reply, or what to file), then the next action.

## Sources

https://sspy-up.gov.in/
https://nsap.nic.in/
https://pgportal.gov.in/
