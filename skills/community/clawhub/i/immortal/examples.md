# Recorded examples

These are historical observations, not current quotes. Re-run the question to obtain fresh evidence.

## Compare two assets

**Prompt** — Compare Bitcoin and Ethereum over the last 365 days. How much downside did each experience, and what data is missing?

**Result** — Both histories contained 364 price observations, so the reader marked both rows partial. Bitcoin had a smaller measured peak-to-trough loss in these samples.

| Asset | Annualized volatility | Maximum drawdown | Daily 95% VaR | Daily 95% CVaR | Sharpe |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bitcoin | 49.66% | 55.58% | 3.87% | 6.25% | −1.003 |
| Ethereum | 62.12% | 60.36% | 4.97% | 7.51% | −0.852 |

Sources were CoinGecko and FRED DGS3MO (rate observation 2026-12-29). [Bitcoin](https://majestify.ai/_/backend/api/metrics/bitcoin?days=365) was calculated at 2026-12-31 07:01:54.035441 UTC and [Ethereum](https://majestify.ai/_/backend/api/metrics/ethereum?days=365) at 07:01:54.390026 UTC. Those links are rolling queries. Displayed figures are rounded. The CLI returned the following counts.

```json
{"ok":0,"partial":2,"unavailable":0,"requests":3,"successful_requests":3}
```

## Check for double counting

**Prompt** — How much observed liquidity appears twice across these two Ethereum Morpho vaults?

**Result** — The selected pair shared seven markets. The summed observation was $51,814,402.77. Counting shared liquidity once yielded $51,812,779.17, a difference of $1,623.60. The difference measures overlap within the pair. It cannot establish the amount someone could redeem.

[Majestify Morpho MCP](https://mcp.majestify.ai/mcp) returned this result for `check_shared_liquidity` at Ethereum block 26748335, 2026-12-31 05:59:47 UTC. The block hash was `0xd8bf7e43c397d96b7776f87860be7fee991d2c0fd7f23c1c971a213c19b8cfd2`. Request arguments:

```json
{"vaults":[{"chainId":1,"address":"0xbeef01735c132ada46aa9aa4c54623caa92a64cb"},{"chainId":1,"address":"0xdd0f28e19c1780eb6396170735d45153d261490d"}]}
```

## Handle an unavailable result

**Prompt** — How much of a hypothetical $100,000 exit from the first vault is covered after competition?

**Result** — At 2026-12-31 06:00:32 UTC the automatic `get_liquidity_depth` request returned HTTP 200 with `isError: true` and `upstream_unavailable`. Competition-adjusted coverage for that request is unknown. Ask which competitors to model explicitly before making a narrower comparison.

**Prompt** — Show me the 30-day metrics for `majestify-unsupported-example`.

**Result** — The [supported catalog](https://majestify.ai/_/backend/api/coins) did not contain that ID when checked at 2026-12-31 07:02:09 UTC. No metrics request was made. The CLI returned this excerpt and exit code 1.

```json
{"status":"unavailable","metrics":null,"limitations":["ID absent from supported catalog"]}
```
