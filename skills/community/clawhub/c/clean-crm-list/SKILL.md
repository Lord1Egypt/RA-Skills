---
name: clean-crm-list
description: Clean a CRM, lead or newsletter list before import. Removes duplicates and broken addresses, asks each mail server whether the mailbox exists (no email is sent) and returns a status, a reason and the next action per row plus a report with totals and cost. Optional company data (name, legal form, address, register and VAT number) from the imprint of German, Austrian and Swiss company websites. Use when the user hands you a contact list, a CSV export or a table and wants it cleaned, verified or enriched before it goes into a CRM or mailing tool. agentsvc.io, pay per call, no account.
---

# Clean a CRM list before import

Two paid calls on agentsvc.io do the work. Both are charged only when they return a result.

| You have | Call | Price |
|---|---|---|
| a block of up to 50 addresses | `email-verify-batch` | $0.15 per block |
| 30 addresses or fewer left over | `email-verify`, one call per address | $0.005 |
| a company domain, company data wanted | `company-enrich` | $0.01 |

1,000 addresses in full blocks cost $3. Up to 30 addresses the single check is cheaper or equal, from 31 use a block.

## Steps

1. Read the list. Lowercase and trim the addresses, drop empty rows, duplicates and anything that is not an email address. These cost nothing.
2. Work out the cost: full blocks of 50, then the rest (one more block if it is more than 30 addresses, otherwise single checks). Tell the user the total and wait for a yes before the first paid call.
3. Check the addresses.
4. Write one row per address: `email`, `status`, `reason`, `next_action`.
5. Give a closing report with totals and cost only, no addresses.

## Check a block

```sh
curl -s -X POST https://agentsvc.io/api/v1/proxy/email-verify-batch \
  -H "Authorization: Bearer $AGENTSVC_TOKEN" -H "Content-Type: application/json" \
  -H "X-Agentsvc-Client: clean-crm-list-skill/1.0.0 (clawhub)" \
  -d '{"emails":["jane@example.com","john@example.org"]}'
```

`data.results[]` has `email`, `status` and `reason` per address. `data.send_to` lists the addresses that are safe to mail, `data.retry` those whose server did not answer.

## What to do with each status

- `deliverable`: import.
- `undeliverable`: remove.
- `catch_all`: import, but say that the mailbox cannot be confirmed.
- `risky`: disposable address or full mailbox, let the user decide.
- `unknown`: the server did not answer, try again later. Do not call it invalid.

## Company data, only if the user wants it

```sh
curl -s -X POST https://agentsvc.io/api/v1/proxy/company-enrich \
  -H "Authorization: Bearer $AGENTSVC_TOKEN" -H "Content-Type: application/json" \
  -d '{"domain":"tchibo.de"}'
```

One call per company domain, not per address. Skip free mail providers (gmail.com, gmx.de, web.de and so on). `data.company` has `name`, `legal_form`, `address`, `register` and `vat`; fields the imprint does not show are null. Names of natural persons are left out on purpose. Works best for sites from Germany, Austria and Switzerland. Give this step its own cost line and ask before running it.

## Try it free

```sh
curl -s -X POST https://agentsvc.io/api/v1/try/email-verify-batch -H "Content-Type: application/json" -d '{}'
```

## Paying

With a credit token in `AGENTSVC_TOKEN`: a free start credit at https://agentsvc.io/start, more at https://agentsvc.io/credits. Without a token each endpoint answers 402 and any x402 client pays it in USDC (Base, Solana, Polygon or Arbitrum): https://agentsvc.io/docs#quickstart.

## In n8n

A ready workflow with example table, cost limit and report: https://agentsvc.io/templates/crm-import-n8n.json?ref=clawhub

## Rules

Never start a paid call before the user agreed to the total. Never ask for a private key in the chat; read the token from the environment. Only process lists the user is allowed to process. No email is sent to any address.

Guide: https://agentsvc.io/guides/clean-crm-list
