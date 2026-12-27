---
name: in-exam-result-checker
description: Open an exam result page, explain the scorecard, normalisation and cut-off in plain words (result, SSC, UPSC, NTA, scorecard, cut off).
homepage: https://upsc.gov.in/
metadata:
  {
    "openclaw": { "emoji": "📊", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "higher-education",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["aspirants", "students"],
        "evidence": "https://upsc.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Exam result and cut-off checker

## When to use

- "SSC result kaise dekhein"
- "Explain my scorecard and normalisation"
- "Cut off se mera score kitna door hai?"

## What you need

The exam name, the roll number or registration number and date of birth, and the exam body's site. The user logs in themselves.

## Steps

1. Ask which exam. Open its official result page; for UPSC the page is https://upsc.gov.in/. For other bodies, ask the user for the link from the notice.
2. Ask the user to enter their roll number and date of birth, and to type the captcha.
3. Read the scorecard: marks per section, total, rank if shown, and status (qualified, not qualified).
4. Explain normalisation if the exam uses it: scores from different shifts are scaled so shifts are comparable, so the raw and final score may differ.
5. Compare with the official cut-off notice for the user's category, if published. Quote the page and the date.
6. If the result is not out, say so and point to the notice page. Do not guess release dates.
7. If a captcha or OTP appears, stop and ask the user to type it in the browser themselves. Do not solve or bypass it.
8. If the site is down, slow or shows an error, say so, try at most twice more, and suggest the user try later.
9. If the page looks different from these steps, describe what you see and point the user to the linked official page. Do not guess field names.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.
Do not keep the roll number or date of birth.

## Reply

Reply in the user's language, short, with the key fact first, then the next action. Name the official page the answer came from.

## Sources

https://upsc.gov.in/
