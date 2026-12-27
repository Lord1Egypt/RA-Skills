---
name: in-jeevan-pramaan-status
description: Check whether a submitted digital life certificate was accepted by the pension agency (jeevan pramaan status, DLC accepted, PPO, pension stopped).
homepage: https://pensionersportal.gov.in/
metadata:
  {
    "openclaw": { "emoji": "✅", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "family-elders",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["elders", "pensioners"],
        "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2275162",
        "checked": "2026-12-19",
      },
  }
---

# Check life certificate status

## When to use

- "Mera jeevan pramaan accept hua kya?"
- "Was Papa's digital life certificate accepted?"
- Download the Jeevan Pramaan certificate with the ID.

## What you need

The Jeevan Pramaan ID, the PPO number and the pension body (bank, treasury, EPFO, CPAO).
The user must be logged in on their own machine in the OpenClaw browser where a login is needed.

## Steps

1. Be clear first: the official Jeevan Pramaan page only documents download by Jeevan Pramaan ID, and no status-by-PPO check is confirmed. Acceptance is shown by the pension agency.
2. If the user has the Jeevan Pramaan ID, open https://jeevanpramaan.gov.in/ , find the certificate download, ask the user to enter the ID and any OTP themselves, and confirm the certificate exists and its date.
3. For acceptance, open https://pensionersportal.gov.in/ and look for the pensioner's own status or PPO section. Ask the user to log in themselves.
4. If the portal shows no status, tell the user to ask the pension disbursing bank branch or office, and to check the next pension credit or the bank SMS.
5. Read back any status text exactly as shown; do not guess acceptance.
6. Do not press any submit or upload button. If the page is down, shows an error or no longer matches these steps, stop, tell the user, and give the official link to try again later or ask at the local office.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language.
First line: accepted, not shown, or could not check.
Then the next action: which office to ask.

## Sources

https://pensionersportal.gov.in/
https://jeevanpramaan.gov.in/
https://pib.gov.in/PressReleasePage.aspx?PRID=2275162
