---
name: in-tithi-reminder
description: Set Telegram or WhatsApp reminders for festivals, vrats, ekadashi, tithi birthdays and barsi (festival reminder, ekadashi, janmashtami, yaad dilana).
homepage: https://www.drikpanchang.com
metadata:
  {
    "openclaw": { "emoji": "⏰" },
    "india":
      {
        "area": "festivals-culture",
        "access": "public_page",
        "languages": ["hi", "en"],
        "users": ["elders", "families", "women"],
        "evidence": "https://www.drikpanchang.com/contribution/why-contribute-drik-panchang.html",
        "checked": "2026-12-19",
      },
  }
---

# Festival and vrat reminders

## When to use

- "Ekadashi se ek din pehle yaad dilana"
- "Remind me about Janmashtami"
- "Papa ki barsi reminder"

## What you need

What to remind (festival, vrat, ekadashi, tithi birthday, barsi), how long before, the chat to send to, the region and city, and for a tithi event the original date of birth or death.

## Steps

1. Work out the exact date for the coming year or years. Compute the tithi locally with an open ephemeris if available, for example https://github.com/webresh/drik-panchanga, or ask the user to send a screenshot of the panchang from https://www.drikpanchang.com. Do not scrape that site; its terms forbid it.
2. Show the list: event, date, weekday and the reminder time. Ask the user to confirm.
3. Only after an explicit yes, create the reminders with OpenClaw's own scheduler. Use the lead time the user asked for, for example one day before and on the morning.
4. If a tithi spans two days, schedule on the day you show and say the priest or family custom decides.
5. Tell the user how to list or cancel reminders in the same chat.
6. Panchang dates shift with region (amanta or purnimanta); ask which one the family follows.

## Privacy

Keep only the event name, date and reminder time. Do not keep birth or death details past what the reminder needs.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language. First line: what is set and when (for example "Ekadashi reminder: 20 Jan, 7 pm"). Then how to change it.

## Sources

https://www.drikpanchang.com
https://github.com/webresh/drik-panchanga
https://www.drikpanchang.com/contribution/why-contribute-drik-panchang.html
