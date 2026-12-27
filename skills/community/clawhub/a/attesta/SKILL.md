---
name: attesta
description: Verify GPU compute on Robinhood Chain and rent verified H100/H200 time. Read onchain verdicts (Match, Mismatch, Insufficient Evidence) from AttestaRegistry, then quote, rent and pay in USDG through the Attesta MCP server.
version: 0.1.0
metadata:
  openclaw:
    homepage: https://www.attestagpu.xyz
    primaryEnv: ATTESTA_API_KEY
    envVars:
      - name: ATTESTA_API_KEY
        required: false
        description: Attesta API key (atk_...) from a wallet sign-in. Only renting needs it; reading verdicts and offers does not.
    requires:
      anyBins:
        - curl
        - node
---

# Attesta

Attesta verifies GPU compute on Robinhood Chain (chain id 4663). Each rental is registered on the onchain **AttestaRegistry** (`0xB2c9002fC057d5A7499b7402dB18DB44440b73C0`). The provider and the buyer each commit a hidden usage report, then reveal it, and the registry finalizes a verdict anyone can recompute: **Match**, **Mismatch** or **Insufficient Evidence**. Attesta is also a marketplace for that compute: H100 and H200 time paid in USDG through Timotheia (formerly Bull) streams, 15 minutes at a time.

## Connect

Remote MCP server, Streamable HTTP, stateless (POST only):

```json
{
  "mcpServers": {
    "attesta": {
      "type": "http",
      "url": "https://api.attestagpu.xyz/mcp",
      "headers": { "Authorization": "Bearer atk_..." }
    }
  }
}
```

- Leave out the header to use only the verification and catalogue tools; they need no key.
- An API key (`atk_…`) comes from a wallet sign-in: `POST https://api.attestagpu.xyz/v1/auth/challenge` with `{"wallet": "0x…"}`, sign the returned message with that wallet, then `POST /v1/auth/login` with `{"nonce", "signature"}`. The key is tied to that wallet.
- Free calls are rate-limited per client; a 429 says when to retry.

## Tools

Verification (read-only, no key):

| Tool | What it does |
|---|---|
| `get_verdict` | One rental's onchain verdict. Give an Attesta job id (`job_…`) or the registry job key (`0x…`). Returns the verdict, the result per field (GPU set, model, count, VRAM, throughput, output hash, billed seconds, price, uptime, start time), the provider's and buyer's commit and reveal status, and the transaction hashes. |
| `list_verdicts` | Recent finalized verdicts, newest first. Optional `provider` (node agent address), `gpu` (`H100`, `H200`), `limit` (1-100). |
| `get_verifier_config` | Validator seats, fees in ATTESTA, the subsidy rate and how it splits the base fee, the subsidy vault balance, and the marketplace's chain, panel and fee tiers. |

Rentals:

| Tool | Key | What it does |
|---|---|---|
| `list_skus` | no | GPU products sold. |
| `search_offers` | no | Available offers, USDG per GPU-hour. |
| `create_quote` | no | A 60-second quote: give exactly one of `hours` or `cap_usdg`. |
| `preview_spend` | yes | Exact cost, fees and remaining caps. Required before every spend below. |
| `reserve_job` | yes | Holds the quoted GPUs for 5 minutes. `confirm: true`. |
| `launch_job` | yes | Starts the job. Returns unsigned Timotheia transactions for the buyer's wallet. `confirm: true`. |
| `submit_payment` | yes | Reports the stream id after the wallet sent a stream transaction. |
| `get_job` / `list_jobs` | yes | Status, current interval and `next_actions`. |
| `extend_job` | yes | Adds hours under the same caps. `confirm: true`. |
| `close_job` | yes | Stops the job; returns cancel transactions that refund unvested USDG. `confirm: true`. |
| `get_receipt` | no | Public receipt: streams, attestation, signed meters, panel votes. |
| `get_policy` / `set_policy` | yes | Spend caps; MCP can only tighten them. |
| `list_credits` | yes | Credits owed for compute that was not delivered, open or paid. |

## Verify a GPU rental

1. `get_verifier_config`: confirm the registry address and the commit and reveal windows (10 minutes each in policy v1).
2. `get_verdict` with the job id or job key.
   - `status: open`: the rental is running.
   - `status: closed`: reports are being committed and revealed. `reports.provider` and `reports.buyer` show which side has committed (`commit_tx`) and revealed (`reveal_tx`).
   - `status: finalized`: `result.verdict` is final; `result.tx_hash` is the finalizing transaction on Robinhood Chain.
3. A `Match` needs both reports to agree. With only one report, the other side's fields stay insufficient and the verdict is `Insufficient Evidence`. Any failed field makes it a `Mismatch`, named in `result.deciding_field`.
4. To recompute it yourself, read the `Revealed` events for the job key on AttestaRegistry and run the open-source comparison in [zyan90/attesta-verifier](https://github.com/zyan90/attesta-verifier).

## Rent and pay

1. `search_offers` → `create_quote` → `preview_spend` (`action: "launch"`). Show the preview to the user.
2. `launch_job` with `confirm: true`. Have the buyer's wallet sign and send each returned transaction (a USDG approval and a Timotheia `createStream`), then call `submit_payment` with the stream id from the `StreamCreated` event.
3. Watch with `get_job`; fund each next interval from `next_actions`. Stop with `preview_spend` (`action: "close"`) and `close_job`; cancel transactions refund what has not vested.

Rules an agent must keep: never set `confirm: true` without a preview the user has seen or a policy allows; never sign a transaction whose target is not the Timotheia Streams contract or USDG from `GET /v1/config`.

## Paying from Base

Attesta settles only on Robinhood Chain (4663) in USDG. An agent holding funds on Base (8453) bridges them first, to its own address on Robinhood Chain, with Timotheia's bridge (powered by Relay). Attesta never bridges or holds funds: the bridge runs directly between your wallet and Relay through Timotheia's quote API.

1. Get a quote: `POST https://api.timotheia.com/api/v1/bridge/quote` with `{"fromChain":"base","toChain":"robinhood","amount":"<USDC>","asset":"stable","user":"<your address>","gasTopupUsd":"0.5"}` bridges Base USDC to USDG on Robinhood Chain. `gasTopupUsd` (up to 1) delivers a little ETH on Robinhood Chain for gas, out of the bridged amount. Or bridge Base ETH to Robinhood ETH with `asset=eth` (`GET https://api.timotheia.com/api/v1/bridge/quote?fromChain=base&toChain=robinhood&amount=<ETH>&asset=eth&user=<your address>`). Bridge a little more than the job total plus Attesta's fee to cover bridge costs (check `expectedOut` and `feesUsd`).
2. Sign and send the returned `steps` on Base (8453) from the same wallet, in order.
3. Poll `GET https://api.timotheia.com/api/v1/bridge/status?id=<quote id>` no more than once every 10 seconds until `status` is `confirmed` (`failed` or `refunded` means stop), then check your USDG and ETH balances on Robinhood Chain.
4. Continue with the normal flow on Robinhood Chain: sign in, quote, spend preview, launch (`launch_job`), sign the Timotheia stream transactions, report the stream ids (`submit_payment`).

Limits: 30 quotes and 600 status checks per hour (on a 429, wait for `Retry-After`), and 10,000 per transfer. Refunds and unused stream balances come back in USDG on Robinhood Chain (4663); to move them back to Base, use the same quote endpoint with `"fromChain":"robinhood","toChain":"base"`.

## Pay per call with x402

Attesta also sells two calls through x402 (pay per request, no account, the paying wallet is the identity): `POST https://api.attestagpu.xyz/x402/v1/quotes` (a quote) and `POST https://api.attestagpu.xyz/x402/v1/holds` (a 5-minute GPU hold). Prices and payment details are listed at `GET https://api.attestagpu.xyz/x402/discovery/resources`.

- A paid route first answers `402 Payment Required` with the payment requirements: x402 v2 `exact` scheme, USDG on Robinhood Chain (`eip155:4663`), paid through Permit2.
- The wallet approves Permit2 for USDG once (a `412 PERMIT2_ALLOWANCE_REQUIRED` says so), signs the payment and retries with the `PAYMENT-SIGNATURE` header; Attesta settles on chain before it answers.
- The SDKs do this for you once they are published: `client.x402.quote(...)` in `@attesta/sdk` and the `attestagpu` Python package.
- If the discovery URL answers 404, x402 is switched off on the server: use the MCP tools and Timotheia streams above.

Job payments (the GPU time itself) never go through x402: they stay on Timotheia streams.
