---
name: in-temple-timings
description: Give opening hours, darshan and aarti timings for a temple, gurdwara, mosque or church from its official site (mandir timing, aarti time, darshan).
homepage: https://tirupatibalaji.ap.gov.in
metadata:
  {
    "openclaw": { "emoji": "🔔", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "festivals-culture",
        "access": "browser_login",
        "languages": ["hi", "en", "te", "ta", "mr"],
        "users": ["elders", "families", "pilgrims", "tourists"],
        "evidence": "https://www.storyboard18.com/amp/how-it-works/spiritual-tourism-puts-devotional-apps-on-growth-curve-ad-spends-up-by-25-54816.htm",
        "checked": "2026-12-19",
      },
  }
---

# Temple timings and aarti schedule

## When to use

- "Siddhivinayak ka timing"
- "Tirupati darshan timings"
- "Mahakal bhasma aarti time"

## What you need

The name of the place of worship and the city, and the date if it is a festival day.
No login is needed for timings.

## Steps

1. Find the official site of the place. For Tirumala use https://tirupatibalaji.ap.gov.in. For others, use the link the user gives or the temple's official page; do not use aggregator or app sites.
2. Mahakal's page https://www.mahakaleshwar.nic.in did not respond in the last check and is unverified. If it does not load, say so and ask the user to check the temple's current official page.
3. Open the page in the OpenClaw browser and read the timings: opening and closing, each aarti or darshan, and any special note for the day.
4. Festival days, eclipses and special events often change timings. If the page says nothing for the date, say that and tell the user to check the page or the temple office the same day.
5. If the page is down, in an image, or asks for a captcha, ask the user to send a screenshot. Do not quote timings from memory.
6. Mention if a ticket or registration is needed and offer `in-temple-darshan-booking`.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the user's travel plans or location.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language. First the timing asked for, with the date checked. Then the other main timings in a short list and the official page.

## Sources

https://tirupatibalaji.ap.gov.in
https://www.mahakaleshwar.nic.in
https://www.storyboard18.com/amp/how-it-works/spiritual-tourism-puts-devotional-apps-on-growth-curve-ad-spends-up-by-25-54816.htm
