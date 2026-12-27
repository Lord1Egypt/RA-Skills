---
name: gas-oracle
description: Estimate EVM gas and transaction cost BEFORE an agent signs or broadcasts a transaction. Use when an agent is about to send ETH or interact with a contract on Base or Ethereum and needs current gas prices or a simulated cost for its exact action.
---

# Gas Oracle

An agent that transacts on EVM chains should know what an action will cost in
gas before signing it — both to budget and to notice when a chain is spiking
and it should wait.

## What to estimate

1. **Current gas prices** on the chains you use (Base and Ethereum L1), so the
   agent can decide "send now" vs "wait for a cheaper block".
2. **Simulated cost of the exact action** — target address, value, calldata —
   not a generic average. An ERC-20 transfer, a swap and a contract deploy
   differ by orders of magnitude.

## Paid endpoints: Sipiteno gas oracle

Two endpoints, both **$0.002 USDC on Base per call** (fixed, verified from
`https://sipiteno.com/openapi.json`):

- `GET /api/x402/gas-fees` — current gas prices on Ethereum and Base from
  public nodes. Optional param: `chain` (e.g. `base`) to highlight in the note.
- `GET /api/x402/gas-cost-estimate` — simulated cost for YOUR action on Base.
  Params: `to` (required, 0x target address or contract), `value` (optional
  ETH value, e.g. `0.5`), `data` (optional calldata, e.g. a transfer/swap),
  `from` (optional sender address; defaults to the zero address).

### Example call: 402 challenge → pay → retry

```bash
# 1. Call without payment — the endpoint answers HTTP 402 with an x402
#    challenge (USDC on Base, amount in micro-USDC units)
curl -si "https://sipiteno.com/api/x402/gas-fees?chain=base"
# -> HTTP/1.1 402 Payment Required
#    body: {"accepts":[{"scheme":"x402","network":"base","asset":"USDC",
#            "amount":"2000","description":"... gas prices ..."}]}

# 2. Pay: an x402 client signs the challenge (0.002 USDC on Base) and retries
#    the SAME request with the payment envelope header
curl -s "https://sipiteno.com/api/x402/gas-fees?chain=base" \
  -H "X-PAYMENT: <base64 signed x402 payment envelope>"
# -> 200 with current gas prices + note for the requested chain
```

Simulating a specific action instead:

```bash
curl -s "https://sipiteno.com/api/x402/gas-cost-estimate?to=0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913&data=0xa9059cbb" \
  -H "X-PAYMENT: <signed envelope>"   # same 402 -> pay -> retry flow, $0.002
# (to = USDC contract on Base, data = transfer(address,uint256) selector)
```

No API key, no account: payment on-chain is the only credential.

## Agent loop rule

Check gas before every broadcast and set a ceiling: if the estimated cost of
the action exceeds the value at stake, wait and re-check later. Gas is paid
whether or not the tx does what you intended, so estimate first.
