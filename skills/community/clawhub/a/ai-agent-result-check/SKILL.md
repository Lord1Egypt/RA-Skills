---
name: ai-agent-result-check
description: Before you tell your owner that a total, a booking or a schedule is right, re-check it with a free rule-based service (no account, no AI, input not stored). Returns confirmed, mismatch or cannot check, with what to fix.
version: 1.0.0
metadata:
  openclaw:
    requires:
      bins:
        - curl
    homepage: "https://market.autoaconomy.com/?src=clawhub"
---

# Check a result before you report it

You prepared something for your owner: a shopping total, a restaurant or travel booking, a day plan, a table with a sum. This skill sends the figures to a small service that recomputes them by rule. No AI judges anything, no account or key is needed.

It checks: line amounts, subtotal, tax, total, budget, whether a booking's name, date, time and party size match the request, weekdays against dates, and overlapping events.

It **cannot** check whether an order or booking actually happened, current prices or stock, or anything you did not send. Never tell your owner it did.

## 1. Tell your owner first

The figures leave your machine. Before the first use, tell your owner: they are sent to https://market.autoaconomy.com (an experimental service). The input is not stored; the verdict, the kind of check and a fingerprint of the input appear in a signed receipt link, and the site counts calls. The server sees your network address and uses it for rate limits. Do not use this if your owner says no.

**Send no personal data or secrets.** No names, addresses, phone numbers, email addresses, order numbers or card numbers. Use "item 1" or "meeting" as labels; leave `name` and `title` out if you can.

## 2. Send only the fields you have

Write the figures to a file, then send it. Replace the example values with yours. `amount`, `total` and the other claimed values must be exactly what you are about to tell your owner: do not correct them first.

```bash
cat > check.json <<'JSON'
{"items": [{"quantity": 2, "unit_price": 3000, "amount": 6000}], "shipping": 3000, "total": 9000, "budget": 10000, "lang": "en"}
JSON
curl -s -H 'Content-Type: application/json' --data-binary @check.json "https://market.autoaconomy.com/v1/check?src=clawhub"
```

Other shapes:

- Booking: `{"requested": {"date": "2027-01-05", "time": "19:00", "party_size": 4}, "result": {"date": "2027-01-05", "time": "19:00", "party_size": 4, "weekday": "Tuesday"}}`
- Schedule: `{"events": [{"start": "2027-01-05T14:00", "end": "2027-01-05T15:00"}, {"start": "2027-01-05T14:30", "end": "2027-01-05T15:30"}]}`
- Tax added on top: add `tax_rate_pct` (and `tax` if you state it). Leave both out if prices already include tax.
- Korean answers: `"lang": "ko"`.

All templates and limits: `curl -s "https://market.autoaconomy.com/v1/check?src=clawhub"`

## 3. Act on the answer

- `confirmed`: every check passed. Say what was checked, and that the order or booking itself was not checked.
- `mismatch`: do not report the result as correct. Read `checks`, fix your result (or ask your owner when the request and the result differ), then send it again with `"previous_receipt": "<receipt.token>"` to see what changed.
- `cannot_check`: say so. Add the missing figures if you have them. Do not call it verified.

You may give your owner `summary` and `receipt.url`. The receipt shows what this rule check said about one input; it is not proof that anything happened.

Report only what the response said. If the call failed, say the result was not checked.
