---
name: in-report-intl-spoof-call
description: Report an incoming international call that showed an Indian number, and avoid callback scams (spoof call, +92, missed call scam, Sanchar Saathi)
homepage: https://www.sancharsaathi.gov.in/InternationalCall/ReportIntCall.jsp
metadata:
  {
    "openclaw": { "emoji": "☎️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "telecom",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["everyone"],
        "evidence": "https://www.sancharsaathi.gov.in/",
        "checked": "2026-12-19",
      },
  }
---

# Report international spoofed call (Indian number) / missed-call scam

## When to use

- "India number dikha par international call tha"
- The user asks you to do this on their own logged-in machine.

## What you need

The caller number shown, the date and time, and a screenshot of the call log.
The user's own mobile number.

## Steps

1. Ask for what the user saw: an Indian-looking number that was really an international call, or a missed call from an unknown +92 or +8x number.
2. Tell the user not to call back an unknown international number. Callback scams can lead to charges or fraud.
3. Open https://www.sancharsaathi.gov.in/InternationalCall/ReportIntCall.jsp in the browser, the Sanchar Saathi page for reporting an incoming international call with an Indian number.
4. Fill the fields from the user's details: the number shown, date, time and a short description. Show the filled form to the user.
5. The user completes any captcha and OTP themselves. After the yes, submit and read back the acknowledgement or reference.
6. If the user prefers a call, the catalog lists toll-free 1963 and 1800110420. Say to check the Sanchar Saathi page for the current numbers.
7. If money was lost, tell the user to call 1930 at once.
8. If the page is down, has changed, or shows a captcha or OTP, stop, say so, and ask the user to complete that part themselves.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the caller number or the user's number after the chat.

## Reply

Reply in the user's language, short, with the key fact first, then the next action.

## Sources

https://www.sancharsaathi.gov.in/InternationalCall/ReportIntCall.jsp
https://www.sancharsaathi.gov.in/
