---
name: in-voter-id-complaint
description: Check the electoral roll and file a voter ID complaint, name deleted or correction, on the ECI Voter Portal (voter list, EPIC, Form 8, 1950).
homepage: https://eci.gov.in/
metadata:
  {
    "openclaw": { "emoji": "🗳️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "civic-complaints",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["voters", "first-time voters"],
        "evidence": "https://voters.eci.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Voter ID and electoral roll complaint

## When to use

- "Voter list se naam kat gaya, kya karun?"
- "Voter ID correction karni hai"
- "Check if my name is in the voter list"

## What you need

The EPIC (voter ID) number, or name, age, state and constituency details.
The user's login on https://voters.eci.gov.in/ and their own phone for the OTP.
For a correction, a photo of the document that proves the right detail.

## Steps

1. Open https://voters.eci.gov.in/ in the OpenClaw browser, on the user's own machine.
2. To check the roll, use the search option on the portal by EPIC number or by details, and read the name, part and polling station shown.
3. If the name is missing or wrong, ask the user to log in. The user types the OTP or captcha.
4. Choose the matching option on the portal for the correction, objection or new entry. Read the form name shown on the page; do not guess a form number.
5. Fill only fields the user gave and the documents they uploaded. Stop before the final step.
6. If the portal is down or has changed, say so, give the link, and tell the user to call Voter Helpline 1950 or visit https://eci.gov.in/.
7. After filing, read out the reference number and tell the user to track it on the portal.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits.
Do not keep the EPIC number after the chat unless the user asks.

## Reply

Answer in the user's language.
First line: found or not found in the roll, or the status of the application.
Then the reference number if any, and the next action.

## Sources

https://voters.eci.gov.in/
https://eci.gov.in/
