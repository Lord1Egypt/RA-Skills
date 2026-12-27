---
name: in-elec-outage-check
description: Check whether a power cut is planned or a fault in your area, from discom outage pages and notices (light kab aayegi, bijli gayi, power cut)
homepage: https://forumofregulators.gov.in/Data/Reports/FoR%20Consumer%20Protection%20Study%20Report.pdf
metadata:
  {
    "openclaw": { "emoji": "🕯️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "utilities",
        "access": "browser_login",
        "languages": ["hi", "en", "te", "ta"],
        "users": ["farmers", "households", "shopkeepers"],
        "evidence": "https://forumofregulators.gov.in/Data/Reports/FoR%20Consumer%20Protection%20Study%20Report.pdf",
        "checked": "2026-12-19",
      },
  }
---

# Is power cut planned or fault

## When to use

- "Light kab aayegi?"
- "Bijli gayi hai, area mein power cut hai kya?"

## What you need

Area or locality, city, discom, and the consumer number if the page needs it.

## Steps

1. Open the discom's outage or planned-maintenance page in the OpenClaw browser; some discoms post PDFs or notices on X. There is no unified API.
2. Open the OpenClaw browser and let the user sign in themselves; never ask for the password in chat. Use login only if the page needs it.
3. Look for the user's area, feeder or substation in the notice. Read the date, time window and reason.
4. If nothing is listed, say it may be a fault and suggest `in-elec-outage-complaint`.
5. If the portal is down, shows a captcha or OTP, or the page layout has changed, say so, ask the user to type the captcha or OTP, and fall back to the linked official page or the discom's helpline printed on the bill.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, or the discom password, in memory or files; show only the last four digits back.
Keep the consumer number only if the user agrees to it being saved.

## Reply

Answer in the user's language, short.
First line: planned cut with time window, or no notice found. Then the next action.

## Sources

https://forumofregulators.gov.in/Data/Reports/FoR%20Consumer%20Protection%20Study%20Report.pdf
