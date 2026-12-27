---
name: in-dl-renewal
description: Renew a driving licence on Sarathi: expiry check, documents, medical Form 1A for age 40 and above, and fill the renewal form (DL renew, licence expired).
homepage: https://sarathi.parivahan.gov.in/sarathiservice/
metadata:
  {
    "openclaw": { "emoji": "🔄", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "vehicles",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["drivers", "elders", "salaried"],
        "evidence": "https://sarathi.parivahan.gov.in/sarathiservice/",
        "checked": "2026-12-19",
      },
  }
---

# Renew a driving licence

## When to use

- "DL renew karna hai"
- "licence expire ho gaya kya karu"
- "When does my licence expire and how do I renew it?"

## What you need

DL number, date of birth, state, and the expiry date (read it from a photo if the user sends one).

## Steps

1. Open https://sarathi.parivahan.gov.in/sarathiservice/ in the browser and select the user's state. Use the state where the licence was issued unless the page says otherwise. The portal is state-wise and needs a captcha or OTP to log in; If a captcha appears, ask the user to type it themselves or send it in chat for this one use; do not try to solve it.
2. Find the licence renewal service. Enter DL number and date of birth. Read the expiry date and tell the user how long is left or how long ago it ended.
3. Read out the documents and fee the page lists. For a medical certificate, the catalog notes Form 1A for users aged 40 and above; confirm the age rule on the page.
4. If the licence has already expired, say that the process or fee may differ and read what the page shows; do not state a grace period.
5. Fill the form with confirmed details, and stop before submit.
6. If the portal is down, errors out or looks different from these steps, do not guess: tell the user, and give the official link to try again later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store the full licence, vehicle, Aadhaar or application number in memory or files; show only the last four characters back.

## Reply

Answer in the user's language. First line: expiry date and whether it can be renewed online. Then documents, fee as shown, and next action.

## Sources

https://sarathi.parivahan.gov.in/sarathiservice/
