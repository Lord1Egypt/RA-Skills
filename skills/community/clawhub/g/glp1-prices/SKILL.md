---
name: glp1-prices
description: What Zepbound, Wegovy, Ozempic, Mounjaro, and compounded tirzepatide or semaglutide cost without insurance today, by dose and US state, with membership fees counted in. Also codes, HSA and FSA, seller checks, Canadian prices, and a weekly price watch. Reads only, no account or key.
version: 1.0.0
metadata:
  openclaw:
    requires:
      bins:
        - curl
    homepage: https://glp1prices.co/developers/connector
    emoji: "\U0001F4B2"
---

# GLP-1 prices

Looks up cash prices at US telehealth clinics, pharmacies and the makers' own programs on GLP1Prices.co. Each price was read on the provider's own page and carries the day it was read. There is no medical information here.

## How to ask

One read-only address, plain JSON in and out:

```bash
curl -s https://glp1prices.co/api/mcp/openclaw \
  -H 'content-type: application/json' \
  -H 'accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"compare_plans","arguments":{"medication":"tirzepatide","dose":"5 mg","state":"TX"}}}'
```

The answer to pass on is the text in `result.content[0].text`. Send only the medicine, dose, state or seller asked about. Never send a name, a contact detail or anything about someone's health.

If OpenClaw has this address as an MCP server already, call the tools there instead.

| `name` | Answers | `arguments` |
| --- | --- | --- |
| `find_prices` | One medicine, lowest first | `medication` ("Zepbound", "Wegovy pill", "compounded semaglutide"), `dose`, `state` |
| `compare_plans` | Plans with fees counted in | `medication` (tirzepatide, semaglutide, zepbound, wegovy), `dose`, `state`, `no_membership`, `cancel_anytime`, `hsa_fsa`, `flat_rate` |
| `plan_dose_costs` | 3, 6 or 12 months as the dose goes up | `medication` (tirzepatide, semaglutide), `start_dose`, `later_dose`, `months`, `state` |
| `provider_prices` | Everything one provider charges | `provider`, `state` |
| `current_offers` | Codes, sales, first-month prices | `medication`, `codes_only` |
| `hsa_fsa_providers` | Who takes HSA or FSA money | `medication`, `cards_only` |
| `check_seller` | What is on record about a seller | `seller` (web address or name), `state` |
| `canada_prices` | Canadian prices | `medication`, `province`, `clinic` |

A dose is written "5 mg", a state as two letters. Only the first argument of `find_prices`, `compare_plans`, `plan_dose_costs`, `provider_prices` and `check_seller` is required.

## Before asking

The dose and the state change the answer: some clinics charge more at higher doses, and not every clinic serves every state. If the person has not said them, ask once.

## In your answer

- Say how the price is billed (a month, every 28 days, a 12-month plan paid at once) and any fee beside it.
- A first-month price is not the monthly price. Give both.
- Name the provider and the day the price was read, and give the page link that came with it.
- Compounded medicines are not FDA-approved. Say so when you name one.
- All of these need a prescription. Whether one suits a person, and at what dose, is between them and a licensed prescriber.
- Some of the links on those pages are from partners of GLP1Prices.co, which might earn a commission.

## A weekly watch

If someone wants to hear when their medicine gets cheaper, offer a scheduled check, and set it only when they say yes. Keep the medicine, dose, state and what they pay now with the task. Once a week is enough, since prices are read at most daily.

Each run, ask `compare_plans` (brands other than Zepbound and Wegovy: `find_prices`) and compare with last week's lowest price for the same kind of plan. Write only when something changed: the provider, the new price and how it is billed, last week's price, any fee or plan length, and the link. A price on a longer plan is not a drop from a monthly one.
