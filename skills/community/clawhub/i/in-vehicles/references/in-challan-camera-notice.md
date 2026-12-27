---
name: in-challan-camera-notice
description: Read a camera or speeding challan notice and explain the offence, due date and options (e-challan, traffic notice, speed camera, challan kya hai).
homepage: https://echallan.parivahan.gov.in
metadata:
  {
    "openclaw": { "emoji": "📸" },
    "india":
      {
        "area": "vehicles",
        "access": "document",
        "languages": ["hi", "en"],
        "users": ["elders", "owners"],
        "evidence": "https://echallan.parivahan.gov.in/index/accused-challan",
        "checked": "2026-12-19",
      },
  }
---

# Explain a camera challan notice

## When to use

- "ye notice kya hai"
- "speeding notice"
- The user sends a photo or PDF of a traffic notice and asks what to do.

## What you need

A clear photo or PDF of the notice, all pages. If the photo is blurry or cut off, ask for a better one.

## Steps

1. Read the notice and pull out: issuing authority, notice or challan number, vehicle number, date, time and place of the offence, the offence and section named, the amount, the due date, and how the notice says to pay or contest.
2. Explain the offence in plain words, using only what the notice says. Do not add amounts or penalties that are not on the notice.
3. Check how payment is asked. Genuine payment is on the official eChallan portal, https://echallan.parivahan.gov.in. If the notice asks to pay through a different link, a UPI ID, or an APK, stop and use `in-challan-fake-check`.
4. Offer the options the notice itself lists: pay, or contest. For contesting, point to `in-challan-dispute`; for paying, `in-challan-pay`.
5. If any field is unreadable, say which one and ask the user to check the original notice. Do not guess a due date.

## Privacy

Do not keep the document or its numbers after the answer; if the user agrees to a reminder, keep only the vehicle's last four characters and the date.

## Reply

Answer in the user's language. First line: offence, amount and due date as printed. Then what it means and the next action.

## Sources

https://echallan.parivahan.gov.in/index/accused-challan
