---
name: in-aadhaar-mask-share
description: Mask the first 8 digits of an Aadhaar image or PDF before you share it (masked Aadhaar, Aadhaar copy, hide Aadhaar number)
homepage: https://uidai.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "🎭"
    },
    "india": {
      "area": "identity-docs",
      "access": "document",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "everyone"
      ],
      "evidence": "https://www.digitalindia.gov.in/press_release/uidai-records-231-crore-aadhaar-authentication-transactions-in-november-8-47-growth-over-nov-2024/",
      "checked": "2026-12-19"
    }
  }
---

# Mask Aadhaar before sharing

## When to use

- "Aadhaar masked copy bhejo"
- "Hide the first 8 digits of this Aadhaar"
- "आधार की मास्क्ड कॉपी बना दो"

## What you need

The Aadhaar image or PDF the user forwards, and who they are sharing it with.

## Steps

1. Check the file: find the 12-digit number. If the file is a password-protected e-Aadhaar PDF, ask the user for the password for this one use, or suggest `in-aadhaar-download` for an official masked PDF.
2. Cover the first 8 digits so only the last 4 show. Check any QR code or second number on the page; the QR still holds data, so tell the user.
3. Check the output: the first 8 digits must be unreadable. Do not return it until you have checked.
4. Tell the user the official masked PDF from myAadhaar (https://myaadhaar.uidai.gov.in) is the safer option; policy is on https://uidai.gov.in.
5. If the agency demands the full number, tell the user to ask them for the reason and suggest `in-aadhaar-virtual-id`.

## Privacy

Delete the forwarded file and the masked copy after sending the reply. Never store full Aadhaar numbers; show only the last four digits.

## Reply

Reply in the user's language. First line: masked file ready, or what failed. Then one reminder about the QR code.

## Sources

https://uidai.gov.in
https://myaadhaar.uidai.gov.in
