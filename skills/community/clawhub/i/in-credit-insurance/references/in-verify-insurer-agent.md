---
name: in-verify-insurer-agent
description: Check an insurance agent's licence or insurer on the IRDAI site and handle fake insurance calls (IRDAI licence check, fake agent, insurance fraud, 1930)
homepage: https://irdai.gov.in
metadata:
  {
    "openclaw": { "emoji": "🛡️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "credit-insurance",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://irdai.gov.in/annual-reports",
        "checked": "2026-12-19",
      },
  }
---

# Verify an insurance agent or insurer

## When to use

- "agent asli hai?"
- "Is this insurer registered with IRDAI?"
- "Someone called saying my old policy bonus is ready and asked me to pay a fee."

## What you need

The agent's full name and licence number if given, or the insurer's name, and what the caller asked for.
Never ask for the user's OTP, card or bank details.

## Steps

1. Open https://irdai.gov.in in the OpenClaw browser.
   The licence lookup is public, with no login; use the site's search to find the agent or insurer lookup.
   A past deep link on agencyportal.irdai.gov.in returned 404, so do not use it.
2. Search the insurer or agent by name or licence number, as the lookup allows.
3. If a captcha appears, ask the user to solve it.
4. Read the result: name, licence or registration status, and validity.
   If the page has no match, say "not found on the lookup", not "fake", and ask the user to check the spelling.
5. If the lookup is down or the page has changed, stop and tell the user to check the IRDAI site themselves.
6. For a suspicious call, tell the user: do not share an OTP, PIN or card details, do not pay any "release fee" or "tax", and do not install apps the caller names.
   Ask them to hang up and call the insurer on the number printed on their policy.
7. If money was lost or the call looks like fraud, point to https://cybercrime.gov.in and the helpline 1930.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the caller's number, the user's policy, PAN, Aadhaar or bank numbers in memory or files.
Show only the last four digits back.

## Reply

Reply in the user's language, short.
First line: "found and valid", "not found" or "cannot verify", then why.
Then the next action, such as reporting at cybercrime.gov.in or calling 1930.

## Sources

https://irdai.gov.in
https://cybercrime.gov.in
https://irdai.gov.in/annual-reports
