---
name: in-revenue-court-status
description: Check status of a revenue court case such as partition or boundary dispute on the state portal (batwara, tehsildar, RCCMS, case status)
homepage: https://www.pib.gov.in/PressReleasePage.aspx?PRID=2210412
metadata:
  {
    "openclaw": { "emoji": "⚖️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "housing-property",
        "access": "browser_login",
        "languages": ["hi"],
        "users": ["farmers", "rural"],
        "evidence": "https://www.pib.gov.in/PressReleasePage.aspx?PRID=2210412",
        "checked": "2026-12-19",
      },
  }
---

# Revenue court (tehsildar) case status

## When to use

- "batwara case ka status"
- "Tehsildar court mein mere case ki next date kya hai?"
- "Boundary dispute case status dekho"

## What you need

The state, the district and tehsil, the case number and year, and the user logged in where the state portal needs it. Ask for the state's official revenue court portal link if the user has it.

## Steps

1. Ask for the state. Each state runs its own revenue court case system and there is no single national portal or API.
2. Ask the user for the portal link or the revenue department site of their state. Open only an official government address. Do not guess a link.
3. Go to case status or cause list, and search by case number, year and court. Read the page menus; names differ by state.
4. Read the status, next hearing date, last order and the court name.
5. If a captcha or OTP appears, ask the user to complete it. If the portal is down or has changed, say so and suggest asking at the tehsil office or the court clerk.
6. Read only; do not submit anything.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, or the user's portal password, in memory or files. Show only the last four digits back. Close the portal session when done.

## Reply

Reply in the user's language, in simple words. First line: current status and next date. Then what the last order said and the next action.

## Sources

https://www.pib.gov.in/PressReleasePage.aspx?PRID=2210412
