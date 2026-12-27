---
name: in-mutation-status
description: Check the status of a mutation (dakhil kharij) or name-change application on a state land-records portal (mutation status, jamabandi, Bhulekh)
homepage: https://upbhulekh.gov.in
metadata:
  {
    "openclaw": { "emoji": "🗺️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "housing-property",
        "access": "browser_login",
        "languages": ["hi", "mr", "te"],
        "users": ["buyers", "farmers", "heirs", "nris", "rural"],
        "evidence": "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2210412",
        "checked": "2026-12-19",
      },
  }
---

# Check mutation status

## When to use

- "Dakhil kharij ka status batao"
- "Mutation kab hoga, application number se dekho"
- "Check my mutation application status on the UP Bhulekh portal"

## What you need

The state, the application or reference number, and the district, tehsil and village or property details if the portal asks.
The user must be able to receive any OTP the portal sends.

## Steps

1. Find the state portal. Examples: https://upbhulekh.gov.in and https://rccms.up.gov.in/ (Uttar Pradesh), https://mpbhulekh.gov.in (Madhya Pradesh), https://jamabandi.nic.in (Haryana), https://jamabandi.punjab.gov.in (Punjab). Other states: ask the user for the portal named on their receipt.
2. Open the portal in the OpenClaw browser, logged in as the user if the portal needs it. Go to the mutation or application status option and enter the application number and the other fields asked.
3. If a captcha or OTP appears, stop and ask the user to type it themselves, or to send it in chat for this one use.
4. Read the status text, the date of last update and the stage (for example notice, objection period, order, record updated). Copy only what the page says.
5. If no record is found, check the digits once with the user, then say the portal may not show it yet and to ask the tehsil office with the receipt.
6. If the portal is down, shows an error or no longer matches these steps, say so, do not guess, and send the user to the official page linked below to check it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep application numbers beyond this chat unless the user asks for a reminder. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language. First line: the current stage and date. Then what usually follows and the next action, for example visit the tehsil if the status is stuck.

## Sources

https://upbhulekh.gov.in
https://rccms.up.gov.in/
https://mpbhulekh.gov.in
https://jamabandi.nic.in
https://jamabandi.punjab.gov.in
https://www.pib.gov.in/PressReleasePage.aspx?PRID=2210412
