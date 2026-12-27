---
name: in-fir-status-by-number
description: Check FIR or complaint status on the Karnataka State Police citizen portal and explain next steps (FIR status, complaint, KSP, police station)
homepage: https://ksp.karnataka.gov.in
metadata:
  {
    "openclaw": { "emoji": "🔎", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-karnataka",
        "access": "browser_login",
        "languages": ["kn", "en"],
        "users": ["victims"],
        "evidence": "https://ksp.karnataka.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# FIR status in Karnataka

## When to use

- "FIR status nodabeku"
- "complaint progress police Karnataka"
- "Meri FIR ka status kya hai Karnataka"

## What you need

The FIR or complaint number, year and police station or district.

## Steps

1. Open https://ksp.karnataka.gov.in and find the citizen services FIR or complaint status option.
2. Enter the FIR number, year and station as the user gave them. If a captcha or OTP appears, stop and ask the user to type it in the browser or send it in chat for this one use; never guess it.
3. Read the status, date, sections if shown and the station.
4. Explain next steps from the status in plain words, such as chargesheet or investigation. This is not legal advice; send decisions to the investigating officer or a lawyer.
5. If no record is found, check the number and year, and tell the user to ask the station.
6. If the page is down, times out or looks different from these steps, tell the user, give the official link, and ask them to try later or check the page directly.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep names or case details after the answer. Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits.

## Reply

Answer in the user's language, Kannada, English or Hindi.
First line: the key fact (status, amount, document or next step).
Then the next action, short, with the official link.

## Sources

https://ksp.karnataka.gov.in
