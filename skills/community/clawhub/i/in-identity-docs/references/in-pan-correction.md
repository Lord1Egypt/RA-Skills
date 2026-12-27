---
name: in-pan-correction
description: Change name, date of birth, address or photo on a PAN with a correction request on the UTIITSL or NSDL portal (PAN correction, PAN me naam badalna).
homepage: https://www.pan.utiitsl.com
metadata:
  {
    "openclaw": { "emoji": "✏️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "identity-docs",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone", "women"],
        "evidence": "https://www.incometax.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Correct or update PAN details

## When to use

- "PAN me naam badalna hai after marriage"
- "पैन कार्ड में पता बदलना है"
- "Update my PAN details"

## What you need

The PAN, the field to change, the proof for the change (such as the marriage certificate for a name change), and the user's choice between the UTIITSL and NSDL portals. The user pays and types OTPs.

## Steps

1. Ask which field needs to change and why. If the cause is a mismatch with Aadhaar, use `in-pan-link-error-fix` first, as it may be the Aadhaar that needs correcting.
2. Open https://www.pan.utiitsl.com (reachable at the time of the catalog check) or the NSDL portal (not verified; ask the user to find it from the income tax site https://www.incometax.gov.in) and choose the PAN change or correction request.
3. Enter the PAN and fill the new details exactly as in the proof. Do not guess spellings.
4. Upload the proofs the form lists; if a file is rejected, use `in-doc-photo-resize`.
5. The portal shows the fee and payment page; the user pays there. You never enter a PIN.
6. On a captcha, OTP, outage or changed page, tell the user and give the link.
7. Note the acknowledgment number and tell the user to keep it.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep uploaded scans, OTPs or passwords after the task ends.

## Reply

Answer in the user's language, short, with the key fact first.
First line: submitted or not, with the acknowledgment number. Then the next action.

## Sources

https://www.pan.utiitsl.com
https://www.incometax.gov.in
