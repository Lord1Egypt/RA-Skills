---
name: in-doc-name-spelling-check
description: Compare the name, date of birth and gender across Aadhaar, PAN and passport scans the user sends and flag mismatches (name mismatch, DOB, spelling).
metadata:
  {
    "openclaw": { "emoji": "🔤" },
    "india":
      {
        "area": "identity-docs",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["everyone", "women"],
        "evidence": "https://www.business-standard.com/india-news/pan-aadhaar-linking-issue-check-steps-to-correct-errors-before-december-31-and-deadline-nc-125122300711_1.html",
        "checked": "2026-12-19",
      },
  }
---

# Check name consistency across IDs

## When to use

- "Mere sab documents me naam same hai?"
- "आधार और पैन में नाम एक जैसा है या नहीं?"
- "Check my name across Aadhaar, PAN and passport"

## What you need

Photos or scans of two or more IDs. Read them locally from what the user sends; no login.

## Steps

1. Read each document and extract name, date of birth, gender and father's or spouse's name where printed.
2. Compare field by field. Report exact differences: spelling, order, initials versus full name, surname after marriage, date format, and a different date.
3. If a photo is blurred, ask for a clearer one; do not fill in unreadable letters.
4. For each mismatch, say which document likely needs correction and point to the official correction process: Aadhaar through UIDAI, PAN via `in-pan-correction`, passport through the Passport Seva site. Say to check the official page for the proof needed.
5. Do not say a mismatch will or will not be accepted by any office; that is the office's decision.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep uploaded scans, OTPs or passwords after the task ends.
Do not keep the images or the numbers read from them; show only the last four digits back.

## Reply

Answer in the user's language, short, with the key fact first.
First line: 'All match' or the number of mismatches. Then a small table of fields and what each document shows, then the next action.

## Sources

https://www.business-standard.com/india-news/pan-aadhaar-linking-issue-check-steps-to-correct-errors-before-december-31-and-deadline-nc-125122300711_1.html
