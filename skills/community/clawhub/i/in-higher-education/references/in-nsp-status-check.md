---
name: in-nsp-status-check
description: Check National Scholarship Portal application status (verified, rejected, paid) and explain next steps (NSP status, DNO, PFMS payment).
homepage: https://scholarships.gov.in/
metadata:
  {
    "openclaw": { "emoji": "📋", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "higher-education",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["students"],
        "evidence": "https://scholarships.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# NSP application status

## When to use

- "Meri scholarship status kya hai?"
- "Has my NSP application been verified by the institute?"
- "NSP scholarship ka paisa kab aayega?"

## What you need

The user logged in to NSP on this machine. Ask for the application ID only if the user wants help reading a screenshot. Never ask for the password.

## Steps

1. Tell the user NSP has no public status page; status shows only after the student logs in at https://scholarships.gov.in/.
2. Open the NSP site in the browser and let the user log in. If a captcha or OTP appears, ask the user to type it themselves. Never type the password yourself.
3. Open the application status or dashboard after login and read: scheme name, application stage (submitted, verified by institute, verified by DNO/SNO, rejected, sanctioned), and any remark.
4. If rejected or returned with a defect, copy the remark, and explain which document or field to fix. Do not edit anything.
5. For payment, tell the user to use the PFMS Track Your Payment option linked from the NSP site, and read the result only if the user opens it.
6. If the page is down, slow or looks different from these steps, say so, do not guess, and point the user to the linked official page to check later.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the NSP password, application ID, bank details or mobile number.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language, short, with the key fact first, then the next action.
First line: the stage and date. Then the remark in plain words. End with the next action: wait, fix the defect with the institute, or check PFMS.

## Sources

https://scholarships.gov.in/
