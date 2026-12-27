---
name: in-oci-status-track
description: Read the status of an OCI application from the OCI portal with the file number and date of birth (OCI status, OCI file number, OCI tracking)
homepage: https://ociservices.gov.in
metadata:
  {
    "openclaw": { "emoji": "🔎", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "nri",
        "access": "browser_login",
        "languages": ["en", "hi"],
        "users": ["nris"],
        "evidence": "https://ociservices.gov.in",
        "checked": "2026-12-19",
      },
  }
---

# OCI application status tracker

## When to use

- "Status of my OCI application"
- "OCI ka status batao"
- "Mera OCI abhi tak approve nahi hua?"

## What you need

The OCI application file number and the date of birth, or a screenshot of the status page. The user solves the captcha.

## Steps

1. Open the status page on https://ociservices.gov.in in the OpenClaw browser. Look for the registration or application status option.
2. Enter the file number and date of birth as the user gives them. If a captcha appears, ask the user to type it. There is no API.
3. Read the status text and any date, office or remark shown. Explain in plain words what the stage means.
4. If the status shows a query, rejection or documents required, quote it and tell the user the page's own next step. Do not guess the reason.
5. If the portal is down, the page layout has changed, or the file number is not found, say so, ask the user to re-check the number and try later, and give the link.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep the file number or date of birth after the chat; show only the last four digits of the file number.

## Reply

Reply in the user's language, short.
First line: the key fact (status, amount, answer or next deadline shown on the official page).
Then the next action for the user, and the official link to check.

## Sources

https://ociservices.gov.in
