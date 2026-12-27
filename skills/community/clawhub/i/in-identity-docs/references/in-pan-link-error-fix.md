---
name: in-pan-link-error-fix
description: Diagnose a name or date of birth mismatch between PAN and Aadhaar from scans and tell which one to correct (PAN Aadhaar mismatch, link error).
homepage: https://www.incometax.gov.in
metadata:
  {
    "openclaw": { "emoji": "🧩" },
    "india":
      {
        "area": "identity-docs",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["salaried", "women after marriage"],
        "evidence": "https://www.business-standard.com/india-news/pan-aadhaar-linking-issue-check-steps-to-correct-errors-before-december-31-and-deadline-nc-125122300711_1.html",
        "checked": "2026-12-19",
      },
  }
---

# Fix PAN-Aadhaar mismatch

## When to use

- "PAN Aadhaar name mismatch error aa raha hai"
- "पैन और आधार में नाम अलग है, लिंक नहीं हो रहा"
- "Why is my PAN Aadhaar link failing?"

## What you need

Photos or scans of the PAN card and the Aadhaar, and the error message the portal shows, if any.

## Steps

1. Read both cards and extract name, date of birth and gender.
2. Compare field by field and list each difference: spelling, initials, order of names, surname change, date, gender.
3. Decide which document likely needs correction: tell the user the one that disagrees with their other proofs (such as the birth certificate or school record) is the one to fix. Say this is an inference.
4. For a PAN fix, offer `in-pan-correction`. For an Aadhaar fix, point to the UIDAI site to find the update options; do not give a fee or step from memory.
5. Small differences, such as initials versus full name, may be accepted by the linking check; say that the check is done by the portal, and ask the user to try the link at https://www.incometax.gov.in and report the exact message.
6. If a photo is unreadable, ask for a clearer one.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep uploaded scans, OTPs or passwords after the task ends.

## Reply

Answer in the user's language, short, with the key fact first.
First line: the mismatch found and which card to correct. Then the next action.

## Sources

https://www.incometax.gov.in
https://www.business-standard.com/india-news/pan-aadhaar-linking-issue-check-steps-to-correct-errors-before-december-31-and-deadline-nc-125122300711_1.html
