---
name: salaryteller
description: Work out take-home pay after tax in the UK, US and Australia, compare a salary or job offers across the three countries, and estimate UK self-employed, capital gains, dividend and rental income tax. Use for questions such as "what is £45,000 after tax?", "what is my paycheck on $75,000 in Texas?" or "is £60,000 in London better than $95,000 in Texas?" Free, no account or API key. Uses the SalaryTeller calculators at salaryteller.com.
version: 1.0.0
metadata:
  openclaw:
    emoji: "💷"
    homepage: https://salaryteller.com/
---

# SalaryTeller: take-home pay and tax calculator

Know what will reach your bank account before you say yes to a job. SalaryTeller (https://salaryteller.com/) works out pay after tax for the UK, the US and Australia, puts one salary through all three countries side by side, and estimates four UK tax bills. Every answer comes with a link that opens the calculator with the figures filled in. The pay and UK tax tools also give the tax year, the date the rates were last checked and the sources.

It is free. There is no account, API key or program to install.

## Set up once

This skill uses SalaryTeller's remote MCP server. If no tool with `salaryteller` in its name is available, show the user this command and ask before running it, because it changes their OpenClaw settings:

```bash
openclaw mcp add salaryteller --url https://salaryteller.com/mcp --transport streamable-http
```

If the Gateway is running, add `--no-probe` to the end. Then start a new chat so the tools load. MCP tools are included in the `coding` and `messaging` tool profiles, but not in `minimal`.

To remove it: `openclaw mcp unset salaryteller`

## Choose the tool

OpenClaw may show these names with a `salaryteller__` prefix.

| The user asks about | Tool | Needed |
|---|---|---|
| UK pay after tax, 2026/27 | `calculate_uk_take_home_pay` | `amount` |
| US paycheck, 2026 or 2027 | `calculate_us_take_home_pay` | `amount`, `state` |
| Australian pay after tax, 2026–27 | `calculate_australian_take_home_pay` | `amount` |
| One salary in three countries, or two or three job offers | `compare_take_home_pay` | `salaries` |
| UK sole trader tax bill | `calculate_uk_self_employed_tax` | `income` |
| UK tax on selling a second home, shares, crypto or a business | `calculate_uk_capital_gains_tax` | `sale_price`, `purchase_price`, `asset`, `income` |
| UK tax on dividends | `calculate_uk_dividend_tax` | `dividends`, `other_income` |
| UK tax on rent | `calculate_uk_rental_income_tax` | `rent`, `other_income` |

## Before calling

- Ask for a needed figure that is missing. Never guess a salary, a US state or a person's other income.
- Check which tax year the user means. The UK self-employed, dividend and rental tools use 2025-26 unless told otherwise. The US tool uses 2027.
- `amount` is per year unless `period` says otherwise. For hourly pay, set `period` to `hour` and give `hours_per_week`.
- In Australia, ask whether the amount includes super if it is not clear.
- Send only the figures the tool asks for. Never send a name, address, employer, tax file number, National Insurance number or Social Security number.

## When answering

1. Give the main figure first, such as pay per month after tax, with the currency and tax year.
2. If `warning` is not empty, put it next to the figure. For US states other than California, New York and the nine that do not tax wages, the result covers federal taxes only.
3. State the settings that matter, such as region, filing status, pension or student loan.
4. Mention anything in `not_included` that could change the answer for this person.
5. Give the `url` from the result so the user can check the figures and change them.
6. Say it is an estimate and not tax advice.

If a tool fails or is not available, say so and link to https://salaryteller.com/. Do not work out the tax from memory.

## Limits

- UK pay: tax codes without an allowance number, such as BR, D0 and K codes, are not covered.
- US pay: standard deduction only, with no tax credits.
- Australian pay: residents for tax purposes only.
- Country comparisons do not include living costs.
- Dividend tax is personal tax only, not Corporation Tax.

## Privacy

The figures you enter are sent to salaryteller.com to work out the answer and are not kept. Cloudflare runs the server and carries the request. The site keeps daily totals of how often each calculator is used, with nothing about individual people. Full policy: https://salaryteller.com/privacy/

## Example

User: "What is £45,000 after tax in Scotland with a 5% pension?"

Call `calculate_uk_take_home_pay` with:

```json
{ "amount": 45000, "region": "scotland", "pension_percent": 5 }
```
