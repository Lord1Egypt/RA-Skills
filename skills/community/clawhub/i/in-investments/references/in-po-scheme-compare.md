---
name: in-po-scheme-compare
description: Compare post office schemes NSC, KVP, MIS, SCSS, RD and TD by goal, lock-in and current rates (post office scheme, small savings, NSC, KVP, TD).
homepage: https://indiapost.gov.in/banking-services/saving
metadata:
  {
    "openclaw": { "emoji": "⚖️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "investments",
        "access": "browser_login",
        "languages": ["hi", "en", "mr", "te", "ta"],
        "users": ["elders", "farmers", "rural", "women"],
        "evidence": "https://rbi.org.in/Scripts/BS_ViewBulletin.aspx?Id=24499",
        "checked": "2026-12-19",
      },
  }
---

# Compare post office schemes

## When to use

- "post office me kahan paisa lagaun"
- "Which post office scheme is best for 5 years?"
- "Bachon ya budhape ke liye kaun si scheme?"

## What you need

The goal (monthly income, lump sum, safe savings), amount, time period, the user's age and whether they need tax saving.

## Steps

1. Ask the inputs above.
2. Open https://indiapost.gov.in/banking-services/saving in the OpenClaw browser and read each scheme's rate, term and limit. Also try https://www.nsiindia.gov.in/; it had a TLS certificate error on 2026-12-19, so do not click through a warning.
3. Keep only the schemes that fit the user's goal and age, and show them in a short table: rate, lock-in, payout type, limit. Use only what the pages show.
4. Mention tax treatment only as the official page states it, and tell the user to confirm with a tax professional.
5. Do not pick one for the user; say which fits the stated goal and why, and where to open it (the post office).

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the user's savings or family details.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short. First line: the key number or answer. Then the assumptions used, then the next action.

## Sources

https://indiapost.gov.in/banking-services/saving
https://www.nsiindia.gov.in/
https://rbi.org.in/Scripts/BS_ViewBulletin.aspx?Id=24499
