---
name: in-explain-cibil-report
description: Read a CIBIL, Experian, Equifax or CRIF report and explain accounts, enquiries, late payments, utilisation (CIBIL score, credit report, CRIF)
homepage: https://www.cibil.com
metadata:
  {
    "openclaw": {
      "emoji": "📊"
    },
    "india": {
      "area": "credit-insurance",
      "access": "document",
      "languages": [
        "hi",
        "en"
      ],
      "users": [
        "salaried",
        "self-employed",
        "students"
      ],
      "evidence": "https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12553",
      "checked": "2026-12-19"
    }
  }
---

# Explain my CIBIL report

## When to use

- "Mera CIBIL score kam kyun hai?"
- "Ye credit report samjhao"
- "Why did my score drop after I applied for a card?"

## What you need

The credit report as a PDF or screenshots from CIBIL, Experian, Equifax or CRIF High Mark.
If the user has no report, use `in-get-free-credit-report`.

## Steps

1. Read the report header: bureau name, report date and score. Say which bureau it is, because scores differ between bureaus.
2. List each account: lender, type (credit card, home loan, personal loan, etc.), open or closed, sanctioned amount or limit, current balance, and any overdue amount.
3. Read the payment history grid for each account. Mark every month shown as late, missed or with a days-past-due value, and the latest month.
4. For credit cards, compute utilisation as balance divided by limit for each card and in total. Flag any card above 30%.
5. List the enquiries section: lender, date and type. Count the hard enquiries in the last 6 months.
6. Flag status words that hurt the score: written-off, settled, suspended, doubtful, SMA. Explain each in one plain line.
7. Give the top reasons for a low score, ordered by likely impact: late payments, high utilisation, many recent enquiries, settled or written-off accounts, short history.
8. Spot entries the user may not recognise (an unknown lender, wrong balance). Point the user to the dispute process on the bureau's own site; do not file a dispute yourself.
9. If the PDF is password-protected, ask the user for the password for this one use. If the scan is unreadable, ask for a clearer copy.
10. For an improvement plan, offer `in-improve-credit-score`.

## Privacy

Never store full Aadhaar, PAN, bank account, loan account, policy or card numbers in memory or files; show only the last four digits back.
Do not keep the document after answering unless the user asks.
Do not repeat the user's date of birth, address or phone number from the report.

## Reply

Answer in the user's language.
First line: the key fact (status, amount, deadline or verdict).
Then the details in a short list, then the next action.
If you are unsure of a fact, say so and link the official page.

## Sources

https://www.cibil.com
https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=12553
