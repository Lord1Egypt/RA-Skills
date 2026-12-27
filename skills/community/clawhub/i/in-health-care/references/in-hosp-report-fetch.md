---
name: in-hosp-report-fetch
description: Download a lab report from a hospital portal or health-record page after the user logs in (blood report, lab report, ABHA health record).
homepage: https://newsonair.gov.in/over-104-crore-health-records-linked-to-over-93-crore-abha-accounts/
metadata:
  {
    "openclaw": { "emoji": "🔬", "requires": { "config": ["browser.enabled"] } },
    "india":
      {
        "area": "health-care",
        "access": "browser_login",
        "languages": ["hi", "en"],
        "users": ["urban"],
        "evidence": "https://newsonair.gov.in/over-104-crore-health-records-linked-to-over-93-crore-abha-accounts/",
        "checked": "2026-12-19",
      },
  }
---

# Get lab report from hospital portal

## When to use

- "meri blood report download karo"
- "Get my lab report from the hospital portal"
- "Reports ek jagah save kar do"

## What you need

The hospital or lab name, its portal link from the SMS or bill, and the user to log in. Ask for the patient ID or report number the hospital gave.

## Steps

1. Open the portal link the user gives, which must be the hospital's own page from its SMS, bill or website. Do not search for a similar-looking page.
2. Let the user enter the patient ID, mobile and password. If a captcha or OTP appears, stop and ask the user to type it themselves or send it in chat for this one use.
3. Find the reports or lab results section and select the report the user named by date and test name.
4. Download the report only after the user agrees, and tell them where the file was saved. Do not open other patients' or family members' reports unless the user asks.
5. Offer to read the values and explain the printed reference ranges; do not diagnose.
6. If the portal needs a different login path, such as a health-record app, tell the user and ask which one they use.
7. If the portal is down or times out, say so, give the linked page and ask the user to try again later. If the page layout differs from these steps, describe what you see, do not guess field meanings, and ask the user.

## Approval

Before pressing any button that submits, books, pays, files, cancels or sends, show the user exactly what will be submitted and wait for an explicit yes in chat. Never enter a payment PIN or UPI PIN. Ask the user to type any OTP or captcha themselves, or to send it in chat for this one use.

## Privacy

Do not keep patient IDs, report values or the downloaded file path after the task unless the user asks.
Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Say which report was found and saved, with its date, then offer to explain it.

## Sources

https://newsonair.gov.in/over-104-crore-health-records-linked-to-over-93-crore-abha-accounts/
