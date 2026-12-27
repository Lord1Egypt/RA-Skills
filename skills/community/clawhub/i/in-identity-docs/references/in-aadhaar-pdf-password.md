---
name: in-aadhaar-pdf-password
description: Work out the password of an e-Aadhaar PDF from your name and year of birth (Aadhaar PDF password, e-Aadhaar open, PDF nahi khul raha)
homepage: https://myaadhaar.uidai.gov.in
metadata:
  {
    "openclaw": {
      "emoji": "🔑"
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
      "evidence": "https://www.digitalindia.gov.in/press_release/aadhaar-is-the-worlds-largest-biometricidentity-system-with-approximately-134-crorelive-aadhaar-holders/",
      "checked": "2026-12-19"
    }
  }
---

# Open Aadhaar PDF password

## When to use

- "Aadhaar PDF open nahi ho raha"
- "What is my e-Aadhaar PDF password?"
- "आधार पीडीएफ का पासवर्ड क्या है?"

## What you need

The user's name as printed on Aadhaar and year of birth. The PDF itself is not needed.

## Steps

1. Give the rule: the first 4 letters of the name in capital letters, then the year of birth as 4 digits, with no space. The rule is on the UIDAI e-Aadhaar pages.
2. Ask the user for their name and year of birth, then show the worked example from their answer, for example name RAMESH, born 1990 gives RAME1990. Use their own data.
3. Name shorter than 4 letters or odd spelling: tell them to use the name exactly as printed in Aadhaar and to check https://uidai.gov.in.
4. If it still fails, the file may be corrupt or old. Ask them to download it again from https://myaadhaar.uidai.gov.in, or use `in-aadhaar-download`.

## Privacy

Do not keep the forwarded file or any ID number from it. Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back.

## Reply

Reply in the user's language. First line: the password rule with their example. Then what to do if it still fails.

## Sources

https://myaadhaar.uidai.gov.in
https://uidai.gov.in
