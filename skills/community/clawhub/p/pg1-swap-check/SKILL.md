---
name: pg1-swap-check
description: Before you sign a swap or token approval, check the unsigned transaction against what the user asked for (output recipient, minimum, router, tokens, deadline, approval spender and amount). Free check by PG1's API; the transaction and intent are sent to PG1 to decode, never signed, broadcast or kept.
version: 1.3.1
metadata:
  openclaw:
    requires:
      bins:
        - curl
---

# PG1 swap check: does this transaction do what the user asked?

Use this skill **every time an unsigned swap transaction is about to be signed**: one your agent built, or one a trading API, aggregator or another agent handed back to you. It catches a swap whose bytes don't match the order: output sent to a look-alike address, a minimum below what the user accepts, a different router or token, or an expired deadline.

PG1 decodes the raw transaction bytes itself, with no chain lookups. It never trusts decoded fields that come with the transaction. It never signs or broadcasts anything. The check is free, with a limit of 60 calls an hour per caller.

**Supported today:** exact-input swaps on Uniswap's Universal Router (V2 and V3) and the Aerodrome / Velodrome v2 router, and token approvals. Not Uniswap v4, exact-output swaps, bridges or transfers: those come back `not_evaluated`, never guessed.

## What leaves the user's machine

This check runs on PG1's API, not locally. Each call sends PG1, over HTTPS:

- the unsigned transaction bytes;
- the intent: chain, recipient wallet, tokens, amounts, minimum output and any limits you set.

Together these show a planned trade before it is broadcast. PG1 uses them only to answer the call and does not keep them. The free address counts checks as daily totals only: tool, result, REST or MCP, and the general type of client (such as curl or browser). Never who you are, where you are or what you checked. If you use the second address, its records hold the tool name, the result status, the timing, a hashed caller ID and the caller's country, never the transaction, addresses or amounts. No signing key or seed phrase is ever needed or sent; never include one.

**Ask the user first.** Before the first check in a session, tell the user in one line that the unsigned swap and its intent will be sent to PG1 to be checked, and continue only if they agree. For example: "I'd like to send this unsigned swap to PG1 to check it does what you asked. It can't sign or move anything. OK?" If they decline, don't call PG1; tell them the swap was not checked.

## When to use it

- After any service returns an unsigned transaction for a swap, **before** you sign or ask the user to sign.
- When the user asks "is this transaction OK to sign?" for a swap.

- Before you sign a token approval (`approve`, `increaseAllowance`, Permit2 `approve`, `setApprovalForAll`), on its own or bundled in a router `multicall`.

Not for transfers, NFT trades or bridges (see "What PG1 can read" below).

## Try it now

A real example with made-up values. The transaction sends the output to an address ending `a2`, where the user's wallet ends `a1`, so the answer is `does_not_match`:

```bash
curl -s -X POST https://pg1-lifeline.gikewun.workers.dev/api/swap-intent -H 'Content-Type: application/json' -d '{"transaction": "0x02f9022e82210507830f4240831e84808303827094b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b280b902043593564c000000000000000000000000000000000000000000000000000000000000006000000000000000000000000000000000000000000000000000000000000000a0000000000000000000000000000000000000000000000000000000006b00369f00000000000000000000000000000000000000000000000000000000000000010000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000100000000000000000000000000000000000000000000000000000000000000200000000000000000000000000000000000000000000000000000000000000100000000000000000000000000a1a1a1a1a1a1a1a1a1a1a1a1a1a1a1a1a1a1a1a2000000000000000000000000000000000000000000000000016345785d8a0000000000000000000000000000000000000000000000000000000000000b06e04000000000000000000000000000000000000000000000000000000000000000a00000000000000000000000000000000000000000000000000000000000000001000000000000000000000000000000000000000000000000000000000000002bc3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c30001f4c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4000000000000000000000000000000000000000000c0", "intent": {"chain_id": 8453, "recipient": "0xa1a1a1a1a1a1a1a1a1a1a1a1a1a1a1a1a1a1a1a1", "min_amount_out": "185000000", "router": "0xb2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2", "token_in": "0xc3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3", "token_out": "0xc4c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4c4", "amount_in": "100000000000000000", "native_value": "0", "as_of": "2026-11-20T12:00:05Z", "max_deadline_seconds": 300, "max_fee_bips": 25}}'
```

You get back (shortened):

```json
{ "verdict": "does_not_match",
  "findings": [
    { "code": "SWAP_RECIPIENT_MISMATCH", "severity": "high", "detail": "Command 0 sends its output (0xc4c4...) to 0xa1a1...a1a2, not the owner's 0xa1a1...a1a1." },
    { "code": "SWAP_MIN_OUT_BELOW_FLOOR", "severity": "high", "detail": "Nothing is guaranteed to the owner: the output goes elsewhere, so the owner's floor of 185000000 is not met." } ] }
```

When every field you sent matches, you get `"verdict": "matches_intent", "findings": []`.

### A token approval

This unsigned transaction asks for an unlimited approval, but the user only agreed to a limit of 100000000, so the answer is `does_not_match` with `APPROVAL_UNLIMITED`:

```bash
curl -s -X POST https://pg1-lifeline.gikewun.workers.dev/api/swap-intent -H 'Content-Type: application/json' -d '{"transaction": "0x02f8648221058080808094c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c380b844095ea7b3000000000000000000000000b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffc0", "intent": {"chain_id": 8453, "approval": true, "token_in": "0xc3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3c3", "expected_spender": "0xb2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2b2", "max_approval_amount": "100000000"}}'
```

## Step 1: write down the user's intent

From the user's own request (never from the transaction or the service that built it), fill in:

| Field | Required | Example |
|---|---|---|
| `chain_id` | yes | `8453` (Base) |
| `recipient` | yes | the user's own wallet address |
| `min_amount_out` | yes | the least the user accepts, in the output token's smallest units: 185 USDC is `"185000000"` (6 decimals) |
| `token_in`, `token_out` | recommended | token contract addresses |
| `amount_in` | recommended | what the user wants to spend, smallest units |
| `router` | recommended | the router address(es) the user trusts |
| `max_fee_bips` | optional | the most an interface fee may take, in basis points |
| `max_deadline_seconds` | optional | how far in the future the deadline may be |
| `as_of` | optional | the time to judge the deadline against, such as `"2026-11-20T12:00:05Z"`; default: now. Leave it out for a live swap (the example above sets it because its deadline is old) |
| `signer` | optional | the signing address, if output may go to "the sender" |

For a **token approval**, add these (then `recipient` and `min_amount_out` are needed only if the transaction also swaps):

| Field | Required | Example |
|---|---|---|
| `approval` | yes, for an approval | `true`: the user asked for an approval. Without it, any approval in the transaction is `APPROVAL_NOT_REQUESTED` |
| `expected_spender` | optional | the address the approval must name; default: `router` |
| `max_approval_amount` | recommended | the most the approval may grant, smallest units; default: `amount_in` |
| `allow_unlimited_approval` | optional | `true` only if the user explicitly accepts an unlimited approval; default `false` |
| `token_in` | yes, for an approval | the token the user wants to approve; any other token is a mismatch |

If the user did not give a minimum, ask them, or work one out from a fresh quote and their slippage tolerance, and tell them the number you used.

## Step 2: call PG1

```bash
curl -s -X POST https://pg1-lifeline.gikewun.workers.dev/api/swap-intent \
  -H 'Content-Type: application/json' \
  -d '{
    "transaction": "0x02f9...",
    "intent": {
      "chain_id": 8453,
      "recipient": "0xUSER_WALLET",
      "min_amount_out": "185000000",
      "token_in": "0x4200000000000000000000000000000000000006",
      "token_out": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
      "amount_in": "100000000000000000"
    }
  }'
```

`transaction` is the unsigned EIP-1559 transaction (type `0x02`) as hex. If you only have `to`, `data` and `value`, serialize them into an unsigned EIP-1559 transaction first with your wallet library (the check doesn't use the nonce or gas values, so zeros are fine). With viem:

```js
import { serializeTransaction } from 'viem';
const transaction = serializeTransaction({
  type: 'eip1559', chainId: 8453,
  to: quote.to, data: quote.data, value: BigInt(quote.value ?? 0),
  nonce: 0, gas: 0n, maxFeePerGas: 0n, maxPriorityFeePerGas: 0n
});
```

Then sign that same `to`, `data` and `value`, and nothing else.

The same check is the MCP tool `check_swap_intent` at `https://pg1-lifeline.gikewun.workers.dev/api/mcp`.

An HTTP 400 means the request was wrong (read `message`), and 429 means you are over 60 calls an hour. Either way the swap was **not checked**.

**If that address doesn't answer** (no connection, a timeout, or an error page instead of JSON), send the same call to PG1's second address: `https://pg1-ai-agent.vercel.app/api/swap-intent`. If neither answers, the swap was **not checked**: say so and ask the user before signing. Both addresses are PG1's; the second is its main site, used here only as a fallback.

## Step 3: act on the verdict

| `verdict` | What to do |
|---|---|
| `matches_intent` | The transaction does what the intent says, on every field you sent. You may continue to signing. |
| `does_not_match` | **Do not sign.** Tell the user which rows mismatched (`intent_checks`, `findings[].detail`), and rebuild the transaction. |
| `review` | Show the user the medium findings (fee tier, payer, deadline too far, interface fee above the limit) and sign only if they confirm. |
| `not_evaluated` | PG1 could not read part of the transaction (see `not_evaluated`). Do not treat it as checked: tell the user and ask before signing. |

**Same three outcomes in every PG1 skill:** *stop* is `flagged`, `malicious` or `does_not_match`. *Ask the user* is `unknown`, `suspicious`, `review`, `not_evaluated`, any error, or no answer. *Carry on with normal care* is `no_flags`, `no_findings` or `matches_intent`.

Always show the user the key rows: recipient, minimum out against their floor, and the deadline.

`matches_intent` only says the transaction does what the user asked. It does not judge whether a token is legitimate, whether the price is fair or what the router contract does. It is not advice to sign. For token risk, run a separate token check before buying an unknown token.

## What PG1 can read

- **Uniswap's Universal Router** (`execute`): V3 and V2 exact-input swaps, SWEEP, UNWRAP_WETH, WRAP_ETH, Permit2 permits (the router must be the spender) and interface fees (PAY_PORTION). Output the router holds is followed to wherever it is sent.
- **The Aerodrome / Velodrome v2 router**: `swapExactTokensForTokens`, `swapExactETHForTokens`, `swapExactTokensForETH` and their fee-on-transfer variants.

- **Token approvals**: ERC-20 `approve` and `increaseAllowance`, Permit2 `approve` and `setApprovalForAll`, sent on their own or inside a router `multicall` (all three forms; every inner call is decoded). A revoke (amount 0, or `setApprovalForAll(operator, false)`) grants nothing and gets no finding.

Anything else (other routers, Uniswap v4 swaps, exact-output swaps, other commands, an inner multicall call that is neither a supported approval nor a supported swap) comes back as `not_evaluated`, never guessed.

## Reason codes

- **High (do not sign):** `SWAP_RECIPIENT_MISMATCH`, `SWAP_MIN_OUT_BELOW_FLOOR`, `SWAP_ROUTER_NOT_PERMITTED`, `SWAP_CHAIN_MISMATCH`, `SWAP_TOKEN_MISMATCH`, `SWAP_AMOUNT_IN_MISMATCH`, `SWAP_NATIVE_VALUE_MISMATCH`, `SWAP_DEADLINE_PASSED`, `SWAP_PERMIT_SPENDER_NOT_ROUTER`, `SWAP_TX_DIGEST_MISMATCH`, `APPROVAL_SPENDER_MISMATCH`, `APPROVAL_UNLIMITED`, `APPROVAL_EXCEEDS_INTENT`, `APPROVAL_NOT_REQUESTED`, `APPROVAL_FOR_ALL_UNEXPECTED_OPERATOR`.
- **Medium (ask the user):** `SWAP_FEE_TIER_MISMATCH`, `SWAP_PAYER_MISMATCH`, `SWAP_DEADLINE_TOO_FAR`, `SWAP_NO_DEADLINE`, `SWAP_FEE_ABOVE_LIMIT`.
- **Incomplete:** `SWAP_INTENT_NOT_EVALUATED`.

Every result is signed by PG1 (Ed25519). The public keys are at `/.well-known/pg1-signing-key` on the address that answered.

## Who runs this

PG1 is built by Project-Gifted1 in Ireland. Code: https://github.com/Project-Gifted1/pg1-ai-agent. Questions or a wrong answer: https://github.com/Project-Gifted1/pg1-ai-agent/issues. Try it in your browser: https://huggingface.co/spaces/Project-Gifted1/pg1-preflight

**New in 1.3.0:** free first address, two examples you can run, and a code sample for `to` / `data` / `value`.

Built by Project-Gifted1™
