---
name: company-financials
description: "Annual accounts and financial statements of private and listed companies: revenue, profit, assets, equity. From official registers in 14 markets."
version: 1.0.0
metadata:
  openclaw:
    requires:
      bins:
        - curl
    homepage: https://www.tradingagentapp.com/developers
---

# Company financials from official filings

Look up what a company filed: revenue, profit, assets, equity, cash flow and other lines of its annual accounts. Private and listed companies, about 4.3 million, in the United States, Japan, South Korea, Taiwan, France, Belgium, Denmark, Sweden, Estonia, Slovakia, Latvia, Uzbekistan, New Zealand (registered charities) and Australia (large entities).

Use this skill when the user asks for a company's annual report figures, balance sheet or income statement, wants to compare companies, or checks a supplier or customer.

## How to call

The data comes from Trading Agent Data, a service of WU Capital Limited, at `https://www.tradingagentapp.com/api/mcp`. No account or key is needed for each company's most recent reported fiscal year. Only that year is returned: for an earlier year, see Limits.

Every request is one POST. Change only `name` and `arguments`. Keep the quoted `'JSON'` marker, so that a company name with quotes in it cannot reach the shell.

```bash
curl -sS -X POST https://www.tradingagentapp.com/api/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  --data-binary @- <<'JSON'
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"search_companies","arguments":{"query":"LEGO A/S","market":"DK"}}}
JSON
```

In the reply, one line starts with `data: `. The answer is the JSON text in its `result.content[0].text`.

What is sent: the company name, ticker, market and metric names in the request. Nothing else from the user's machine is needed, so do not add it.

## Steps

1. **Find the company.** `search_companies` with `query`, and `market` if the user names a country: `US`, `JP`, `KR`, `TW`, `FR`, `BE`, `DK`, `SE`, `EE`, `SK`, `LV`, `UZ`, `NZC`, `AU`. One name can match companies in several markets. If it is not clear which one the user means, list the matches and ask.
2. **With a register number, skip the search.** The ticker is the number and the market: `54562519.DK`, `0403091220.BE`, `775670417.FR`, `5560356163.SE`, `10238429.EE`, `35942894.SK`, `40003032949.LV`. If the name comes back as `null`, nothing is on file under that number: search by name.
3. **Read the figures.** `get_latest_fundamentals`:

   ```json
   {"ticker":"54562519.DK","metric":"revenue,net_income,equity","compact":true}
   ```

4. **Compare up to ten companies.** `compare_companies`:

   ```json
   {"tickers":["54562519.DK","0403091220.BE"],"metric":"revenue,net_income","compact":true}
   ```

5. **Unknown metric name?** `get_coverage` with `{"compact":true}` lists the names and markets. If a reply has `metrics_not_found`, take the name from that list.

## Give the answer

- State each figure with its currency, period end, date (`filed`) and register.
- Say whether the accounts are the group's (consolidated) or the company's own (solo) when `basis` says so. `reported` means that the reply does not say.
- End with the `attribution` notice of each register used, once and in full. The registers' terms ask for it.
- If a figure is missing or `null`, say so. Do not estimate it. A `0` is what the company filed, for example a holding company without sales.
- For a year, use the row whose `fp` is `FY`. A company that files quarterly can have a quarter as its latest value.

## Read the figures correctly

- Many small Danish and Belgian companies file gross profit in place of revenue. Report it as gross profit.
- `stale: true` means that the company has filed since without that figure, so it is not current.
- Taiwan: a quarterly value is that quarter alone. `filed` is the legal deadline of the report.
- Sweden, Slovakia, Latvia and New Zealand charities: `filed` stands in for the filing date. `get_coverage` says how each is set.
- Amounts are in the currency of the filing. Do not add or rank amounts in different currencies.

## Limits

- 60 requests a minute and 2,000 a day. On an error that names a limit, wait. Do not repeat in a loop.
- Earlier years, and what was on file on a past date, need a licence key: https://www.tradingagentapp.com/developers
- Danish company data may not be used for direct marketing.
- The data holds no share prices, forecasts, credit scores, ratings or information about individuals. Do not turn it into buy or sell advice.
- The figures have their own terms of use. Each reply links them under `licence`.
