---
name: in-anyror-8a
description: Show Gujarat 8A holding account (khata) details from AnyROR for a khata number or name (8A, khata, holding, Gujarat land record)
homepage: https://anyror.gujarat.gov.in/
metadata:
  {"openclaw": {"emoji": "🌾", "requires": {"config": ["browser.enabled"]}}, "india": {"area": "state-gujarat", "access": "browser_login", "languages": ["gu", "hi", "en"], "users": ["farmers"], "evidence": "https://anyror.gujarat.gov.in/", "checked": "2026-12-19"}}
---

# View 8A holding account

## When to use

- "8A khata batavo"
- "Mera khata number se 8A nikalo"
- "Show the 8A holdings for this khata number"

## What you need

District, taluka, village and either the khata number or the holder's name. The user types the captcha.

## Steps

1. Open https://anyror.gujarat.gov.in/ in the OpenClaw browser and choose the 8A (holding account) option.
2. Select district, taluka and village, then enter the khata number or the name as the page asks.
3. The page uses a captcha and has no open API. Ask the user to type the captcha. If a captcha or OTP appears, stop and ask the user to type it in the browser themselves.
4. Read the result: khata number, holder names and the survey numbers listed under it with their areas.
5. Explain that 8A lists all survey numbers held under one khata, and that the 7/12 of each survey number shows its own details. Offer `in-anyror-7-12` for any survey number.
6. If the page is down, errors out or looks different from these steps, do not guess: tell the user, give the link and ask them to try later or check the official page.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep holder names or survey numbers after the answer unless the user asks.

## Reply

Reply in the user's language (Gujarati, Hindi or English), short. Put the key fact first (status, amount, due date, missing document), then the next action.

## Sources

https://anyror.gujarat.gov.in/
