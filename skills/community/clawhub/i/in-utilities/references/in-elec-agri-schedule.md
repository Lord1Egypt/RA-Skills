---
name: in-elec-agri-schedule
description: Find the farm feeder supply timing (day or night) and whom to call on failures (khet ki light kab aayegi, agriculture feeder, kisan bijli)
homepage: https://forumofregulators.gov.in/Data/Reports/FoR%20Consumer%20Protection%20Study%20Report.pdf
metadata:
  {
    "openclaw": { "emoji": "🌾", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "utilities",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["farmers"],
        "evidence": "https://forumofregulators.gov.in/Data/Reports/FoR%20Consumer%20Protection%20Study%20Report.pdf",
        "checked": "2026-12-19",
      },
  }
---

# Agriculture feeder supply timing

## When to use

- "Khet ki light kab aayegi?"
- "What is the agriculture feeder supply schedule in my village?"

## What you need

State, district, village or feeder name, and the discom. Ask for these if missing.

## Steps

1. Open the discom's website or app in the OpenClaw browser and look for agriculture feeder schedule, rotation or notices pages.
2. Open the OpenClaw browser and let the user sign in themselves; never ask for the password in chat. Use login only if the page asks for it.
3. Also check the discom's circulars or local notices the user sends (photo or PDF); there is no common API for schedules.
4. Read the day or night slot, the rotation days and the feeder name. If the schedule is not published, say so and do not guess timings.
5. For failures, point to the complaint number printed on the user's bill or on the discom page; for national consumer helpline details see the linked official page.
6. If the portal is down, shows a captcha or OTP, or the page layout has changed, say so, ask the user to type the captcha or OTP, and fall back to the linked official page or the discom's helpline printed on the bill.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers, or the discom password, in memory or files; show only the last four digits back.
Keep the consumer number only if the user agrees to it being saved.

## Reply

Answer in the user's language, short.
Start with the supply hours in plain words, then whom to contact if power does not come.

## Sources

https://forumofregulators.gov.in/Data/Reports/FoR%20Consumer%20Protection%20Study%20Report.pdf
