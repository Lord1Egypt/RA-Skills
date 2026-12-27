---
name: mig-sec-poll
description: Poll SEC catalysts and red flags for US tickers with MIG over keyless MCP. Use for a daily insider buy and 8-K red flag tape, or a quick verdict on one ticker.
---

# Poll SEC catalysts with MIG

MIG v2.0.0 serves a live SEC EDGAR catalyst tape over Streamable HTTP MCP at `https://market-insight-global.com/mcp`. Read-only tools work without a key: 15 free calls per IP per UTC day.

Connect:

```bash
claude mcp add --transport http mig https://market-insight-global.com/mcp
```

## Steps

1. Call `mig_alpha_tape` for the ranked tape. Optional arguments: `signal_type`, `min_score`, `limit`. It ranks open-market Form 4 insider buys (10b5-1 sales and grants removed) and 8-K red flags such as auditor resignations, restatements, C-suite departures and Friday after-close drops.
2. For each ticker you care about, call `mig_ticker_verdict` with `issuer` (ticker or SEC CIK, for example `{"issuer":"AAPL"}`). It returns a verdict, an insider conviction score, red flag count and links to the source filings.
3. Store results by ticker and `as_of_utc` so reruns stay idempotent. Keep the SEC filing links with each record.
4. Go deeper when needed with `mig_insider_trades`, `mig_financials_diff` or `mig_institutional_diff`.
5. For saved watchlists use `mig_watch`, and check quota with `mig_account_status`. Both need a Bearer key (free key via POST `/keys/self-serve`).

On HTTP 429 the keyless daily limit is used up. Wait for the UTC reset or add a key. Keep keys out of stored records.

## Plans (EUR per month)

Free EUR 0, Starter EUR 29, Builder EUR 79, Pro EUR 149. See https://market-insight-global.com/pricing.
