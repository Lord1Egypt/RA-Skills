---
name: in-rent-agreement-expiry-reminder
description: Track a rent agreement's end date, lock-in and rent increase and remind you before renewal or notice deadlines (rent agreement renewal, expiry)
metadata:
  {
    "openclaw": { "emoji": "🔔" },
    "india":
      {
        "area": "housing-property",
        "access": "document",
        "languages": ["en", "hi"],
        "users": ["landlords", "tenants"],
        "evidence": "https://www.businesstoday.in/personal-finance/real-estate/story/model-tenancy-act-how-new-security-deposits-rent-agreement-entry-exit-rules-will-benefit-tenants-landlords-504839-2025-12-03",
        "checked": "2026-12-19",
      },
  }
---

# Rent agreement renewal reminder

## When to use

- "Mera agreement kab khatam hota hai, yaad dilana"
- "Remind me before my rent agreement expires"
- The user sends the rent agreement PDF.

## What you need

The rent agreement as a PDF, photo or text.

## Steps

1. Read the agreement and pull out: start date, end date or term, lock-in period, notice period, rent and any yearly increase, deposit and refund terms, renewal clause.
2. Compute the dates: the last day to give notice and the end date. Show how you got them and ask the user to confirm.
3. Offer reminders at one and a half times the notice period before the end, and one week before the notice deadline. Create them only after the user says yes.
4. If the agreement is not registered or has no renewal clause, say so and suggest a written renewal before it ends.
5. If the user wants to renew, point to `in-rent-agreement-draft`.

## Privacy

Keep only the end date, notice date and landlord's first name for the reminder, and only if the user agrees. Never store full Aadhaar, PAN, bank account or card numbers in memory or files; show only the last four digits back.

## Reply

Reply in the user's language. First line: the end date and the last notice date. Then "Want reminders?".

## Sources

https://www.businesstoday.in/personal-finance/real-estate/story/model-tenancy-act-how-new-security-deposits-rent-agreement-entry-exit-rules-will-benefit-tenants-landlords-504839-2025-12-03
