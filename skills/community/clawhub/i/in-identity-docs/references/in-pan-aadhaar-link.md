---
name: in-pan-aadhaar-link
description: Walk through linking PAN with Aadhaar on the income tax e-filing portal, including the late fee payment (PAN Aadhaar link, challan, inoperative PAN).
homepage: https://eportal.incometax.gov.in/iec/foportal/
metadata:
  {
    "openclaw": { "emoji": "🔗", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["salaried", "shopkeepers"],
        "evidence": "https://www.incometax.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Link PAN with Aadhaar

## When to use

- "PAN Aadhaar link kaise kare?"
- "पैन आधार लिंक करना है, देर हो गई"
- "Link my PAN after the deadline"

## What you need

PAN, Aadhaar number, the mobile linked to Aadhaar, and the user's choice to pay a fee if the portal asks for one. The user types OTPs and makes any payment.

## Steps

1. Open https://eportal.incometax.gov.in/iec/foportal/ in the OpenClaw browser. Check first with `in-pan-aadhaar-link-status` whether the link already exists.
2. Use the 'Link Aadhaar' quick link. Enter PAN and Aadhaar as the user gives them. The name must match as on the Aadhaar; if the portal says there is a mismatch, stop and use `in-pan-link-error-fix`.
3. If the portal asks for a fee, tell the user the amount shown on the page (the catalog notes a fee of Rs 1,000 for a late link; check the page for the current rule) and ask the user to pay on the portal's payment page by challan, using NSDL or UTIITSL. You never enter a PIN or card details.
4. After payment, return to the link page. The payment may take some time to appear; ask the user to wait and retry as the page says.
5. Enter the OTP only if the user types it. On a captcha or OTP, stop and ask the user.
6. If the portal is down or looks different, tell the user, give the link, and ask them to retry later.
7. Check the result with `in-pan-aadhaar-link-status` and give the message the portal shows.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep uploaded scans, OTPs or passwords after the task ends.

## Reply

Answer in the user's language, short, with the key fact first.
First line: linked, in process, or failed, with the portal message. Then the next action.

## Sources

https://www.incometax.gov.in
https://eportal.incometax.gov.in/iec/foportal/
