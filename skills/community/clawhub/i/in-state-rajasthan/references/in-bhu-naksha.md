---
name: in-bhu-naksha
description: Open the Rajasthan village map and plot boundary for a khasra number on Apna Khata and Bhu Naksha (khasra naksha, Rajasthan bhu naksha).
homepage: https://bhunaksha.rajasthan.gov.in
metadata:
  {
    "openclaw": { "emoji": "🗺️", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "state-rajasthan",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["farmers", "land buyers"],
        "evidence": "https://apnakhata.rajasthan.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# Rajasthan Bhu Naksha village map

## When to use

- "khasra ka naksha dikhao"
- "Show me the map of my plot for khasra 123 in my village."

## What you need

District, tehsil, village and khasra number. Ask for any that is missing. These are public pages; no login is needed unless the page asks.

## Steps

Use the OpenClaw browser on the user's own machine. If browser.enabled is off, say so and give the steps below as a guide instead.

1. Open https://apnakhata.rajasthan.gov.in and find the Bhu Naksha link. The page https://bhunaksha.rajasthan.gov.in may also be used.
2. Pick district, tehsil and village from the lists, then search the khasra number.
3. Read the plot shown: its outline, neighbouring khasra numbers, and the area if the page prints it. Describe the map in words and tell the user to open the page to see it.
4. On a captcha, ask the user to type it. If the village has no map, the page is down or it looks different, say so and tell the user to ask the tehsil or patwari for the map.
5. A web map is for information; for a legal boundary dispute point the user to the revenue office.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not store the user's name along with the khasra number. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Answer in the user's language (Hindi, Hinglish or English), short.
First line: the key fact (status, amount, date or yes/no).
Then the next action and the official link to check.

## Sources

https://apnakhata.rajasthan.gov.in
https://bhunaksha.rajasthan.gov.in
