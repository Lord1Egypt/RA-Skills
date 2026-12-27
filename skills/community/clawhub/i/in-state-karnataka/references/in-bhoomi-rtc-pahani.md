---
name: in-bhoomi-rtc-pahani
description: Fetch a Karnataka RTC (Pahani) by survey number on Bhoomi and explain owner, crop, extent and loan columns (RTC, pahani, Bhoomi, survey number)
homepage: https://landrecords.karnataka.gov.in/service2/
metadata:
  {
    "openclaw": { "emoji": "🗺️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-karnataka",
        "access": "browser_login",
        "languages": ["kn", "en"],
        "users": ["farmers", "buyers"],
        "evidence": "https://www.deccanherald.com/opinion/editorial/new-logins-for-old-governance-4119957",
        "checked": "2026-12-19",
      },
  }
---

# Bhoomi RTC (Pahani)

## When to use

- "nanna jameenina RTC beku"
- "pahani download survey no 45"
- "Mere khet ka RTC dikhao survey number 45"

## What you need

District, taluk, hobli, village and survey number (and surnoc/hissa if any). Ask for what is missing.

## Steps

1. Open https://landrecords.karnataka.gov.in/service2/ in the OpenClaw browser and choose the RTC lookup.
2. Select district, taluk, hobli and village, then enter the survey number as the user gave it. The entry notes this form is open with a captcha and no official API.
3. Captcha: ask the user to type it. Never guess it.
4. Read the RTC: owner name(s), extent, crops by year, loans and mutation remarks. Explain each column in simple words in the user's language.
5. Say that the page shows a record and is not proof of title; for a purchase, ask a lawyer.
6. If the page is down, times out or looks different from these steps, tell the user, give the official link, and ask them to try later or check the page directly.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep owner names or survey details after the answer unless the user asks. Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits.

## Reply

Answer in the user's language, Kannada, English or Hindi.
First line: the key fact (status, amount, document or next step).
Then the next action, short, with the official link.

## Sources

https://landrecords.karnataka.gov.in/service2/
