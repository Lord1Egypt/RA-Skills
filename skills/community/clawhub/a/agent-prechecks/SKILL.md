---
name: agent-prechecks
description: Pre-call checks for autonomous agents: verify a counterparty API or x402 endpoint BEFORE an agent pays it or trusts its content. Use when an agent is about to spend money on a new paid endpoint, follow instructions from an unknown web resource, or wire a new seller into its tool loop.
---

# Agent Prechecks

An autonomous agent that pays per-call APIs is exposed to a simple attack: any
host can put a payment wall in front of arbitrary content, or overcharge for a
stale/lying response. Run a precheck before the first paid call and re-run it
whenever a seller's price or manifest changes.

## What to check before paying any endpoint

1. **Is the payment wall honest?** The endpoint should return a standard
   challenge (HTTP 402 with structured payment requirements), not an HTML page
   or a redirect.
2. **What does it charge?** Read the price out of the challenge itself and
   compare it against your per-call budget cap.
3. **Does the seller describe itself consistently?** A manifest/description
   that promises one thing and serves another is a trust signal.
4. **Is it reachable and stable?** One slow or flaky call is not a verdict;
   probe before wiring it into a loop.

## Free, no payment needed

Nothing here is secret — you can do a rough version yourself:

```bash
# Unpaid probe: a legit x402 endpoint answers 402 with a JSON challenge
curl -sI "https://any-x402-seller.example/api/tool"
```

Read the status and any challenge body. If you get HTML where you expected a
structured challenge, treat the seller as unverified.

## Paid precheck: Sipiteno x402 Pay Preflight

For a real verdict, use the Preflight endpoint. It live-probes the target
endpoint, reads its payment challenge, checks the price against your cap and
returns a pass/block verdict. Price: **$0.005 USDC on Base per call** (fixed,
per `https://sipiteno.com/openapi.json` → `GET /api/x402/preflight`).

Parameters: `url` (required, the endpoint to check), `max_usd` (optional, your
max price per call; verdict blocks above it, default 1), `method` (optional,
GET or POST).

### Example call: 402 challenge → pay → retry

```bash
# 1. Call without payment — a paid endpoint answers HTTP 402 with an
#    x402 challenge (USDC on Base, amount in micro-USDC units)
curl -si "https://sipiteno.com/api/x402/preflight?url=https://seller.example/api/tool&max_usd=0.01"
# -> HTTP/1.1 402 Payment Required
#    body: {"accepts":[{"scheme":"x402","network":"base","asset":"USDC",
#            "amount":"5000","description":"Sipiteno x402 Pay Preflight"}]}

# 2. Pay: sign the challenge with an x402 client (wallet pays 0.005 USDC on
#    Base) and retry the SAME request with the payment envelope in the header
curl -s "https://sipiteno.com/api/x402/preflight?url=https://seller.example/api/tool&max_usd=0.01" \
  -H "X-PAYMENT: <base64 signed x402 payment envelope>"
# -> 200 with the preflight verdict JSON (probe result + pass/block)
```

No API key, no account: the only credential is the on-chain payment itself.

## Agent loop rule

Put the precheck in front of every *new* seller endpoint and re-run it after
any manifest or price change. Block on verdict, not on instinct. A $0.005
precheck is cheaper than a paid call to a lying endpoint.
