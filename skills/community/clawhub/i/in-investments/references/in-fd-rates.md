---
name: in-fd-rates
description: Compare fixed deposit interest rates by bank, tenor and senior citizen bonus (FD rates, FD interest, senior citizen FD, byaj dar).
homepage: https://www.rbi.org.in/
metadata:
  {
    "openclaw": { "emoji": "📈", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "investments",
        "access": "browser_login",
        "languages": ["hi", "en", "ta", "te"],
        "users": ["elders", "homemakers", "salaried"],
        "evidence": "https://rbi.org.in/Scripts/BS_ViewBulletin.aspx?Id=24499",
        "checked": "2026-12-19",
      },
  }
---

# Compare FD rates

## When to use

- "FD pe sabse zyada byaj kahan"
- "senior citizen FD rates for 2 years"
- "Compare FD rates for 1 year in SBI and HDFC"

## What you need

The tenor, the amount, whether the depositor is a senior citizen, and the banks to compare.
If no banks are named, ask for two or three.

## Steps

1. Open each bank's own FD rate page in the OpenClaw browser. There is no official API; the rates are public and need no login. Find the page from the bank's official site; do not use third-party rate lists as the source.
2. Read the row for the tenor asked, in both the general and the senior citizen column, and note the effective date the page shows.
3. If a page shows a captcha or asks for an OTP, ask the user to solve it or type the OTP themselves. If the page is down or the layout has changed, say so and give the link to check by hand.
4. Put the banks side by side: rate, senior citizen rate, payout type (cumulative or monthly). Show interest on the user's amount for the tenor as a rough figure.
5. Say that rates change often, and that small finance banks and cooperative banks can carry different risk. For the current deposit insurance limit, send the user to the RBI site.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep names or account numbers; the comparison needs only amount, tenor and age group.
Never store full Aadhaar, PAN, bank account, demat or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language. First line: the best rate found, the bank and the date on its page. Then the others in a short list, then a line that rates must be confirmed with the bank before booking.

## Sources

https://www.rbi.org.in/
https://rbi.org.in/Scripts/BS_ViewBulletin.aspx?Id=24499
