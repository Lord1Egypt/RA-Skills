---
name: in-affordable-housing-lottery
description: Check MHADA housing lottery application and result status on the board portal (MHADA lottery, DDA flat draw, lottery result, application status).
homepage: https://housing.mhada.gov.in
metadata:
  {
    "openclaw": { "emoji": "🏠", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "housing-property",
        "access": "browser_login",
        "languages": ["hi", "mr", "en"],
        "users": ["buyers"],
        "evidence": "https://housing.mhada.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Housing lottery result check

## When to use

- "MHADA lottery result"
- "Mera MHADA lottery ka result dekhna hai"
- "Has my housing board application been selected in the draw?"

## What you need

The lottery scheme name, the user's application number or registered mobile number, and the user's own login on the board portal. If the user names DDA or another board, ask for its portal link; this skill is built for https://housing.mhada.gov.in.

## Steps

1. Open https://housing.mhada.gov.in in the OpenClaw browser and ask the user to log in themselves.
2. Go to the lottery or application section and pick the scheme the user applied to.
3. Read the application number, category, and the result or status shown (for example applied, successful, waiting list, not selected).
4. Note the last date for any next step the page shows, such as document upload or payment, only as printed on the page.
5. If a captcha or OTP appears, stop and ask the user to enter it. If the page is down or looks different from these steps, say so, give the link, and do not guess. Results can take time to appear; if none shows, say the result may not be published yet.
6. For DDA or other boards the portal differs; ask the user for the official link and read the same fields there.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep documents, ID numbers or contact details from this chat beyond the task. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language, short.
First line: the result for the scheme (selected, waiting list or not selected). Then the application number (last 4 digits) and the next action with its date as shown on the portal.

## Sources

https://housing.mhada.gov.in
