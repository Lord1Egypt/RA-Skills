# x402 payment safety

Rules for the paid side of OracleNet. The short form: **discovery is free, a 402
is a question whose request body still reaches ToolOracle, and money moves only
when a human or an explicitly budgeted policy said it may.**

Paid access is **x402 v2 over plain HTTP** at `https://tooloracle.io/v2/<route>`.
The authoritative list of what can be bought is `endpoints[]` with
`status: "live"` in `https://tooloracle.io/.well-known/x402`. MCP tools are not
purchasable. Legacy x402 v1 is disabled: `/x402/<oracle>/mcp/` is not purchasable
and the `X-PAYMENT` header is not accepted. This skill ships no payment code.

## 1. Free discovery comes first, always

Before any metered call:

- `POST /handshake` — free
- `GET /.well-known/*` — free
- `tools/list` on the `<oracle>/mcp/` route — free, and it gives every tool's
  class (`FREE`, `PAID`, `HOLD`)
- `tools/call` of a `FREE` tool — free, and it returns real data
- `POST` to a live `/v2` route **without** a payment header — not charged,
  returns the 402 quote, **but transmits the request body to ToolOracle** (§2a)

Everything you need to make a decision is in that list. There is no reason to
pay in order to find out what something costs.

## 2a. Price preview versus quote request: what leaves the machine

Not being charged and not sharing data are different things.

- **Local price preview:** `GET https://tooloracle.io/.well-known/x402` and read
  `endpoints[].price`. No task data is transmitted; ToolOracle only sees the GET
  request and its metadata (for example your IP address). Use it first.
- **External quote request:** an unpaid `POST https://tooloracle.io/v2/<route>`.
  - **Transmitted:** the request body (exactly the documented input fields of the
    route; for `cve_lookup` one CVE identifier) plus the `Content-Type` and
    `User-Agent` headers and request metadata.
  - **Recipient:** ToolOracle (`tooloracle.io`), the operator of the route. It may
    log the request.
  - **Purpose:** to compute the authoritative x402 v2 payment requirements for
    that exact call.
  - **Never include:** secrets, credentials, personal data, confidential business
    details, wallet material, the user's message, the routing intent, or any field
    the route does not document.
  - **Authorisation:** if the input is not a public identifier, or you are not sure
    it may be shared, ask the principal before sending the quote request. Without
    that approval, report the previewed price and stop.

## 2. A 402 is a price quote, not an error

HTTP 402 means "here is what this costs". It is the intended, healthy response
to an unpaid call of a paid `/v2` route. Do not log it as a failure, do not retry
it, and do not treat it as a transient condition.

The `GET` (discovery) answer of a paid route, observed live on 2026-12-01
(descriptions shortened). **This is a discovery document, not the quote for a
payment.** Its `accepts[]` entries carry extra marketplace fields
(`maxAmountRequired`, `price`, `resource`, `method`, …); a payment whose
`accepted` is copied from here does not match and is refused. For a payment,
use the requirements in the `PAYMENT-REQUIRED` header of the unpaid `POST`:

```
HTTP/2 402
content-type: application/json; charset=utf-8
access-control-expose-headers: PAYMENT-REQUIRED
payment-required: <base64 JSON with the same requirements as the body>
```

```json
{
  "x402Version": 2,
  "resource": {
    "url": "https://tooloracle.io/v2/cve_lookup",
    "method": "POST",
    "mimeType": "application/json"
  },
  "accepts": [{
    "scheme": "exact",
    "network": "eip155:8453",
    "amount": "5000",
    "maxAmountRequired": "5000",
    "price": "$0.005",
    "resource": "https://tooloracle.io/v2/cve_lookup",
    "method": "POST",
    "payTo": "0x11f5…125D (compare with payTo in /.well-known/x402)",
    "asset": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
    "maxTimeoutSeconds": 300,
    "extra": {"name": "USD Coin", "version": "2"}
  }],
  "error": "Use POST with payment payload. See accepts[].method."
}
```

Read `price` for humans and `amount` for machines. `amount` is in the asset's
smallest denomination — USDC has 6 decimals, so `5000` is `$0.005`. **Do not
confuse the two.** Treating `5000` as dollars overpays by a factor of a million.

## 3. The 402 challenge is the only authoritative price

This is the rule most likely to save you. Prices appear in three places and they
do not always agree:

| Source | Trustworthy? |
|---|---|
| `agent.json → pricing_range_usd` | orientation only — a range across the whole mesh |
| `pricing.json` | general policy, explicitly not a contractual guarantee |
| `/.well-known/x402 → endpoints[].price` | which routes are for sale and roughly what they cost |
| price annotations in `tools/list` or legacy documents | **not a quote** |
| **the 402 challenge** | **authoritative for that call, at that moment** |

A tool appearing in `tools/list` is not proof it is callable (`HOLD` tools are
listed but return `tool_unavailable`), and a price written anywhere except the
402 challenge is not a quote. Before paying, get the 402, with a quote request
that follows §2a.

## 4. Check the chain and the asset, not just the number

Before authorising, confirm from the challenge:

- `network` is `eip155:8453` (**Base mainnet**)
- `asset` is the USDC contract `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`
- `payTo` matches what the discovery surfaces publish
- `scheme` is `exact`
- `maxTimeoutSeconds` has not elapsed by the time you would pay

USDC-on-Base via x402 v2 is the live settlement path for the `/v2` routes. But verify it **per challenge** anyway: a challenge naming a different
chain, a different asset contract, or an unexpected `payTo` is a stop condition,
not a rounding detail.

## 5. Budgets

- **No budget stated means no payment.** Absence of a limit is not an unlimited
  limit.
- A budget authorises **that call, up to that amount**. It is not a standing
  balance to spend down.
- **Never split** a task into several calls to stay under a per-call cap. That
  defeats the control and is a policy violation even when each call is cheap.
- If the quote exceeds the budget, stop and report the gap. Do not look for a
  cheaper route and pay for it on your own initiative unless the user asked for
  cheapest-route behaviour.
- Cheap is not free. Ten calls at $0.01 is not "basically nothing" — it is ten
  unauthorised payments.

## 6. Never pay without explicit authority

Required before the principal's x402 v2 client sends a `PAYMENT-SIGNATURE`
header (the legacy `X-PAYMENT` header is not accepted on `/v2` routes):

1. An explicit instruction covering payment, from the calling principal.
2. A stated maximum amount.
3. The quoted price presented **before** payment, including asset and chain.

Any of the three missing → present the quote and stop. "The user asked for the
data and this is the only way to get it" is not authorisation.

## 7. After settlement

- Check the response for the delivered result **and** for the settlement
  evidence: the `PAYMENT-RESPONSE` header carries the settlement transaction,
  the `x-t82-receipt` header an Ed25519 payment receipt (key:
  `https://tooloracle.io/v2/_t82/receipt-key`).
- Record the transaction reference in `provenance`.
- The receipt can be checked with the free **offline** verifier documented at
  `https://tooloracle.io/docs/receipt-verify/` (`receipt_verify`). It runs on the
  principal's machine; it is not an HTTP verification API and not an MCP tool.
  Running it is the principal's decision. `VALID` proves the signature and the
  binding to the kept body only. It does not prove that the key is still
  trusted or unrevoked (no revocation list is published), and it does not prove
  settlement. `UNKNOWN` (exit code 2) is never `VALID`. If the receipt was not
  verified, report it as present but not verified.
- A failed or refused call answers non-2xx and is not settled; such error
  bodies may carry `"settled": false`.
- Payment settling is not the same as the result being correct. Apply the same
  verification rules as for a free call — see `verification.md`.

## 8. When settlement status is unclear — do not retry

If a call times out, or the connection drops, or you cannot tell whether payment
settled:

**Stop. Do not repeat the call.** A retry after an ambiguous settlement can pay
twice for one result. Report the ambiguity, include the transaction reference if
you have one, and let a human resolve it. `maxTimeoutSeconds` in the challenge
tells you how long the quote is valid — it does not tell you whether your
payment landed.

The only safe automatic action after an ambiguous settlement is **none**.

### 8a. One authorization, one attempt

- Each signed payment authorization is sent **once**. After any paid attempt
  the gateway treats it as spent: re-sending it is answered with HTTP `409`
  (`payment_attempt_spent`, `retryable_with_same_payment: false`), even when
  nothing was charged. Never re-send an authorization.
- A `402` after signing, or a `503` with `"charged": false` and no
  `PAYMENT-RESPONSE` header, is a **confirmed non-settlement**. A new attempt
  needs a new quote, a new authorization and the principal's **explicit**
  approval. Never create a replacement authorization automatically.
- A `409` `payment_already_settled_result_retrievable` means an earlier
  attempt **did** settle: do not pay again. The 409 body's `retrieval`
  object describes how the payer can fetch the result without a new payment:
  an `x-payment-retrieval` header carrying an EIP-191 signature by the paying
  wallet over `retrieval.message_template`. That is a signature by the
  principal's key, so it is the principal's decision; this skill does not
  create it.
- Anything else that leaves the status open (timeout, dropped connection,
  other `5xx`, `200` without `PAYMENT-RESPONSE`) is **uncertain**: stop and
  reconcile as above. For reconciliation keep the `x-t82-intent` header
  value if the response had one, otherwise the payer address and the
  authorization nonce, plus the time of the attempt.

## 9. Testing

- Never execute a production payment in a test, a smoke run, or CI.
- The bundled `smoke_test.py` performs no payment in any mode and has no code
  path that sends a payment header.
- To exercise the paid path safely, POST a **public test input** (for example
  `{"cve_id": "CVE-2021-44228"}`) to a live `/v2` route **without** a payment
  header and assert you got a 402 with a well-formed `accepts[]`. That tests the
  whole quote flow and is not charged. Never use real user or customer data as
  test input: the body is transmitted (§2a).
- Never place a private key, wallet seed, or funded credential in a test fixture,
  an environment variable used by CI, or a skill argument.

## 10. Quick checklist

Before any `PAYMENT-SIGNATURE` is sent:

- [ ] Free route checked first, and it cannot serve this
- [ ] The route is listed `live` in `/.well-known/x402` (local price preview)
- [ ] The quote request carried only the documented input, and that input was
      a public identifier or its disclosure was approved (§2a)
- [ ] 402 challenge obtained and read
- [ ] `network` is Base mainnet, `asset` is the expected USDC contract
- [ ] `payTo` matches the published discovery surfaces
- [ ] `amount` converted from the asset's 6 decimals correctly
- [ ] Price shown to the calling principal
- [ ] Explicit authorisation given for this call
- [ ] Quoted price is within the stated budget
- [ ] A plan for what to do if settlement is ambiguous — and that plan is "stop"
