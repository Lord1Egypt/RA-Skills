---
name: in-birth-death-certificate
description: Get a Karnataka birth or death certificate via e-Janma or the local body, fix name errors and explain late registration (janana pramana patra, BBMP, GBA)
homepage: https://ejanma.karnataka.gov.in/
metadata:
  {
    "openclaw": { "emoji": "👶", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-karnataka",
        "access": "browser_login",
        "languages": ["kn", "en"],
        "users": ["families"],
        "evidence": "https://www.deccanherald.com/india/karnataka/number-of-requests-for-services-on-seva-sindhu-portal-increasing-1125995.html",
        "checked": "2026-12-19",
      },
  }
---

# Birth and death certificate

## When to use

- "janana pramana patra download"
- "death certificate Bengaluru BBMP"
- "Birth certificate me naam galat hai kaise sudharein"

## What you need

Name, date and place of birth or death, and the parent or spouse name. Ask whether the event was recent, old or unregistered.

## Steps

1. Open https://ejanma.karnataka.gov.in/ and find the certificate search or download option. For Bengaluru also check https://bbmp.gov.in. The entry says no public API and OTP login, and some URLs did not respond on 2026-12-19.
2. Ask the user to log in. If a captcha or OTP appears, stop and ask the user to type it in the browser or send it in chat for this one use; never guess it.
3. Search by registration number, or by name and date, and read the certificate details.
4. For a name error or late registration, read the instructions on the portal or local body page and list the documents asked for; do not invent time limits or fees. Tell the user to confirm with the local registrar.
5. Fill an application only with details the user gave; show it and submit after approval.
6. If the page is down, times out or looks different from these steps, tell the user, give the official link, and ask them to try later or check the page directly.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep personal numbers from what the user sends. Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits.

## Reply

Answer in the user's language, Kannada, English or Hindi.
First line: the key fact (status, amount, document or next step).
Then the next action, short, with the official link.

## Sources

https://ejanma.karnataka.gov.in/
https://bbmp.gov.in
