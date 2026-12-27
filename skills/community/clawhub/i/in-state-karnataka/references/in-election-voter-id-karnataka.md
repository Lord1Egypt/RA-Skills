---
name: in-election-voter-id-karnataka
description: Check the Karnataka electoral roll and explain Form 6 and Form 8 for voters, EPIC download (voter list, voter ID, EPIC, Form 6, CEO Karnataka)
homepage: https://ceo.karnataka.gov.in
metadata:
  {
    "openclaw": { "emoji": "🗳️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-karnataka",
        "access": "browser_login",
        "languages": ["kn", "en"],
        "users": ["voters"],
        "evidence": "https://ceo.karnataka.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Karnataka voter ID and roll

## When to use

- "voter list Karnataka"
- "EPIC download"
- "Mera naam voter list mein hai ya nahi Karnataka"

## What you need

Name, age or date of birth, relative's name, district and assembly constituency, or the EPIC number.

## Steps

1. Open https://ceo.karnataka.gov.in for the state electoral roll links and https://voters.eci.gov.in for the national voter services. The entry says there is no API.
2. Choose search by details or by EPIC number and enter what the user gave.
3. Captcha: ask the user to type it.
4. Read the result: name, part number, polling station. If not found, explain Form 6 is the usual form for a new voter and Form 8 for corrections or shifting, and confirm on the portal.
5. To file a form, ask the user to log in, show the form and submit only after approval. Aadhaar and OTP are typed by the user.
6. If the page is down, times out or looks different from these steps, tell the user, give the official link, and ask them to try later or check the page directly.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the EPIC number or address. Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits.

## Reply

Answer in the user's language, Kannada, English or Hindi.
First line: the key fact (status, amount, document or next step).
Then the next action, short, with the official link.

## Sources

https://ceo.karnataka.gov.in
https://voters.eci.gov.in
