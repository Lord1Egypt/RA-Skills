---
name: katana-japan-stock-screener
description: Find and research Japanese stocks with Katana. Screen about 3,800 listed companies by financials, 10-year aggregates, custom formulas, and words in annual securities reports (EDINET), look at one company's 10 years, and judge a shortlist against what the reports state. Use when the user asks for Japanese companies or stocks that fit an idea, a theme, or financial conditions, or asks about one Japanese listed company.
version: 1.0.0
metadata:
  openclaw:
    homepage: https://katanascreener.com/en/mcp/
---

# 刀-Katana Japan Stock Screener

Katana is a hosted MCP server. This skill contains instructions only and installs no code.

## Account and cost

- A Katana account is required. Registration is free.
- Tool calls are limited per day (Japan time): 50 for registered users, 500 on a paid plan.
- `judge_qualitative` is charged to the user's Katana AI budget. New accounts get a small free allowance; beyond that it needs a paid plan on katanascreener.com. The other five tools are not charged. Pricing: https://katanascreener.com/en/pricing/

## Connect

If the Katana tools are not available, the user adds the server and signs in once:

```bash
openclaw mcp set katana '{"url":"https://mcp.katanascreener.com/mcp","transport":"streamable-http","auth":"oauth"}'
openclaw mcp login katana
```

Sign-in happens on Katana's own page. Never ask for a password in chat. No API key is needed.

Setup help: https://katanascreener.com/en/mcp/

## Tools

| Tool | What it does | Charged |
|---|---|---|
| `list_metrics` | Metric keys, names, units, missing counts, and the syntax for period aggregates and custom formulas | No |
| `list_preset_screens` | Published screens (Graham, Piotroski, Magic Formula and others) | No |
| `screen_companies` | Filter all companies by metrics, aggregates, custom formulas, words in annual reports, and share of sales by business | No |
| `company_financials` | One company's latest metrics and up to 10 fiscal years, with segments, major shareholders, and stated targets when available | No |
| `read_filing` | Passages from the main sections of one company's latest annual report (in Japanese as filed) and the EDINET link | No |
| `judge_qualitative` | Judge companies against yes/no questions from their annual reports: pass, review, or fail | Yes, AI budget |

## Find companies that fit an idea

1. Settle what the request means. If a word could pick out different companies, ask one or two short questions. Otherwise go ahead.
2. Send each part to the source that can settle it:
   - results, valuation, dividends, ownership, orders, overseas sales: metrics. Find the keys with `list_metrics`.
   - a policy or aim the company states: `word_conditions`, with the word as written in Japanese reports, limited to the section where it is stated.
   - how much of sales a business makes up: `segment_conditions`.
   - what it sells, to whom, on what terms: `judge_qualitative`.
   - forecasts, reputation, or future events: not in the filings. Say so, or use past results instead.
3. Run `screen_companies`. Show the conditions used, the number of matches, and the data timestamp. Let conditions drop only clear mismatches.
4. If the remaining question is about what the business is, offer `judge_qualitative` on the remaining companies.

## Judge a shortlist

1. Write each question in English, as a yes/no statement the annual report can support or contradict. One statement per question, and as few questions as decide the fit.
2. Tell the user how many companies and which questions, and that it uses their AI budget. Run `judge_qualitative` only after they agree.
3. With 50 or more companies, the first call judges 20 as a trial and returns a `trial_id`. If the trial passes nearly all, nearly none, or the wrong companies, reword the question. Otherwise repeat the call with the `trial_id`.
4. With 200 or more companies, nothing runs until the call is repeated with `confirmed: true`. Send it only after the user agrees.
5. If `unjudged_sec_codes` comes back, continue with those codes.
6. Show the companies that passed, with the passage behind each. `review` means the report did not confirm it, not that the company failed.

## Look at one company

1. Use the 4-character securities code (for example `7203`). If you only have a name, find the code with `screen_companies` or ask.
2. Run `company_financials` with `years: 10`, show a table by fiscal year, and point out turning points and losses.
3. To see why the numbers moved or what the business does, read the sections with `read_filing`.

## Reading the data

- Amounts are in JPY. Ratios are decimals (0.03 = 3%).
- Price-based metrics are as of each fiscal year end, not current prices.
- Null means unavailable, not zero.
- The data comes from annual reports. For companies the user wants to pursue, check later earnings results and announcements, and give the date of each source.
- Reply in the language the user wrote in.

Katana provides data and screening only. It does not recommend securities or place trades.

Privacy: https://katanascreener.com/en/privacy.html
Terms: https://katanascreener.com/en/terms.html
Support: support@katanascreener.com
