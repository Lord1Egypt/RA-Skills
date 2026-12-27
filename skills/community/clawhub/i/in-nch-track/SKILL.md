---
name: in-nch-track
description: Track a National Consumer Helpline docket, read the company reply and plan next steps (NCH, consumer complaint, docket number, shikayat).
homepage: https://consumerhelpline.gov.in/
metadata:
  {
    "openclaw": { "emoji": "📋", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "civic-complaints",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["consumers"],
        "evidence": "https://www.freepressjournal.in/business/national-consumer-helpline-receives-one-lakh-complaints-per-month-hike-in-grievance-registration-through-whatsapp",
        "checked": "2026-12-19",
      },
  }
---

# Track NCH docket

## When to use

- "Docket 1234567 ka status"
- "NCH ka reply aaya kya"
- "Has the company answered my consumer complaint?"

## What you need

The docket number, and the user signed in on the NCH site (login or OTP). If the docket number is missing, ask for it.

## Steps

1. Open https://consumerhelpline.gov.in/ in the OpenClaw browser and ask the user to sign in. Open the page in the OpenClaw browser. The user signs in themselves. If a captcha or OTP appears, stop and ask the user to enter it, or to send the OTP in chat for this one use. If the site is down, shows a maintenance notice, or the page layout differs from these steps, tell the user, give the official link, and ask them to try later. Do not guess fields.
2. Go to the docket status section and enter the docket number the user gave. Read the current status, the company name, and the latest company reply with its date.
3. If the company has replied, summarise the reply in plain words and say whether it answers the complaint. If there is no reply, say so and give the date of the last update.
4. If the user wants a nudge or escalation, use the options the portal itself shows for that docket. Draft the text of the reminder or escalation and show it to the user first.
5. If the portal shows no escalation option, say so and point to the official site to check the current process.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Never store full Aadhaar, PAN, bank account or card numbers; show only the last four digits back. Keep nothing from the user's documents after the task unless they ask.

## Reply

Reply in the user's language, short. Put the key fact first (status, reply, or what to file), then the next action.

## Sources

https://consumerhelpline.gov.in/
