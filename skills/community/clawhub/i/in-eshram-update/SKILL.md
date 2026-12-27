---
name: in-eshram-update
description: Update your e-Shram profile: occupation, bank account, address or skills on the e-Shram portal (e-Shram update, bank add, UAN).
homepage: https://eshram.gov.in/
metadata:
  {
    "openclaw": { "emoji": "✏️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "employment-labour",
        "access": "browser_login",
        "languages": ["hi"],
        "users": ["unorganised", "workers"],
        "evidence": "https://pib.gov.in/PressReleasePage.aspx?PRID=2303053",
        "checked": "2026-12-19",
      },
  }
---

# Update e-Shram profile

## When to use

- "e-shram me bank add karna"
- "Update my address on e-Shram"
- "e-Shram profile mein kaam badalna hai"

## What you need

The user's UAN or Aadhaar-linked mobile for the OTP, and the new details.
For a bank change, the bank account number and IFSC from a passbook.

## Steps

1. Open https://eshram.gov.in/ in the browser and ask the user to log in. If a captcha or OTP appears, ask the user to type it themselves, or to send it in chat for this one use.
2. Find the profile or update section. Pick the part to change: occupation, bank, address or skills.
3. Enter the new values the user gave. Read bank details from a passbook photo if sent, and ask the user to confirm each digit.
4. Show the old and new values side by side and wait for the user's yes before saving.
5. After saving, read the confirmation. Tell the user what changed.
6. If the portal rejects the bank (for example a mismatch), say so and point to a CSC or the portal's help page.
7. If the page does not load or times out, say so, do not guess, and ask the user to try again later or open the linked official page.
8. If the page looks different from these steps, tell the user what you see, follow the on-screen labels, and do not click a button you cannot read.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back. Do not keep the UAN, Aadhaar, OTP or bank numbers.

## Reply

Answer in the user's language.
First line: updated or the reason not.
Then what the user should check next.

## Sources

https://eshram.gov.in/
https://pib.gov.in/PressReleasePage.aspx?PRID=2303053
