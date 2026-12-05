# Paying for Hub calls

Use this procedure for a priced operation. Reuse a configured wallet/client and the user's existing task budget; do not ask for approval again because the skill was loaded. A quote is not a payment, and a funded wallet is not automatically an x402 client.

## 1. Establish a usable wallet and client

1. Discover the host's wallet/payment tools first. Identify its public address, supported chain, supported x402 version/schemes, per-call limit, task budget and persistent spending record. Confirm that it can sign EIP-712 typed data without exposing the key to the model.
2. Read the wallet's native USDC balance on Base, chain ID 8453 (`eip155:8453`), token `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`, six decimals. ETH, bridged USDC and USDC on another chain are not this balance. Recheck the listing's live accepted assets; use integer atomic amounts (10,000 = 0.01 USDC).
3. If no wallet is configured, provision/connect one through the host's protected wallet or masked credential setup, then have it funded for the authorised scope. Never collect a key/seed in chat, command arguments, URLs, logs or a skill file. Do not replace an existing funded wallet merely because a call failed. If secure wallet setup is unavailable, identify that precise missing capability.
4. Check both schemes when needed: fixed and request-counted calls use `exact`/EIP-3009; metered calls use `upto`/Permit2. An exact-only client cannot pay for metered model inference.

The remote MCP endpoint does not own a wallet. Its connection alone enables discovery/free calls, not payment. The bundled `airnodehub.mjs` CLI also remains unsigned; it cannot be made to pay by supplying a key argument.

The official `@api3/airnodehub-mcp` bridge is still marked unpublished and its registry entry is absent at the last check. Check its current publication and token support before recommending it; do not give an unusable npx command. A separately configured x402 payer works without that bridge.

For a programmable host without an x402 wrapper, the published `@x402/evm@2.33.0` supports both schemes. Install it in the host payment application's directory, not by modifying this skill's locked free helper. Use a directory with its own package.json (run npm init -y there if new), and confirm npm prefix points to that directory before installing:

```sh
npm install --save-exact --ignore-scripts @x402/evm@2.33.0 viem@2.58.10
```

Use a host-owned signer/account handle and a Base public client. The SDK builds authorizations; it does not supply a funded wallet, enforce your budget, reconcile receipts or verify Hub data for you. Keep those responsibilities in the host adapter described below. A wallet with only an address or generic send-transaction support is insufficient unless it can produce the required typed-data signatures.

## 2. Obtain and validate the unpaid quote

Read the selected listing's Airnode document and exact operation schema. Preserve its expected signer, URL, payment recipient and allowed assets. Check all price maps:

- `prices`: fixed price, paid with exact.
- `unitPrices`: unit price; the unsigned request's quote determines the full request price.
- `meteredPrices`: upto ceiling; not the final bill.
- Operation-level `x-airnode-price`, `unitsPerCall` or `meteredBy` also indicate pricing. Missing flat `priceUsd` does not mean free.

Send the exact request once without payment. Direct HTTP returns 402 with base64 JSON in `PAYMENT-REQUIRED`; MCP returns `isError:true` with the x402 requirements in `structuredContent`. This first challenge is normal, not a failure or evidence of insufficient funds.

Choose one `accepts` entry. Before signing, validate x402Version 2, the resource URL, expected recipient, chain, asset, integer amount, scheme, token domain and short expiry against the live document and wallet policy. Do not copy a recipient/facilitator address from an old example. For upto, check the offered `extra.facilitatorAddress`, `assetTransferMethod:permit2` and the advertised gas-sponsoring extension with the configured payer's policy. A changed or unsupported offer needs investigation, not relaxed checks.

For fixed prices, compare the atomic quote with the published operation price. For counted/metered requests, enforce the authorised ceiling even when the exact cost cannot be independently computed. If an inference quote exceeds the limit, reduce the requested output cap only when that still serves the task; available balance does not override per-call limits.

Reserve the full amount/ceiling in a durable, atomic budget record BEFORE signing. Enforce confirmed spending plus every outstanding reservation plus this quote against the task budget. Share that record across attempts, workers and restarts; recreating a client must not reset spending permission. Serialize signing if reservations cannot be updated atomically.

Finish with a validated quote, a funded compatible signer and a recorded reservation.

## 3. Sign the right authorization

The following JavaScript is the signing step for the published SDK, not a standalone wallet or unchecked auto-paying fetch wrapper. `challenge` and `requirement` are the validated objects from step 2. `account` is the host's protected signing handle; `publicClient` is its Base RPC client. The host must enforce the validated recipient, amount, chain, spender and deadline in its signer policy, and retain the reservation if any signed payload might have escaped.

```js
import { ExactEvmScheme } from '@x402/evm/exact/client';
import { UptoEvmScheme } from '@x402/evm/upto/client';

export async function buildPayment({ challenge, requirement, account, publicClient }) {
  if (challenge.x402Version !== 2 ||
      !['exact', 'upto'].includes(requirement.scheme) ||
      requirement.network !== 'eip155:8453' ||
      await publicClient.getChainId() !== 8453) {
    throw new Error('Unsupported payment protocol, scheme or chain');
  }
  const signer = {
    address: account.address,
    signTypedData: (typedData) => account.signTypedData(typedData),
    readContract: (args) => publicClient.readContract(args),
  };
  const scheme = requirement.scheme === 'exact'
    ? new ExactEvmScheme(signer)
    : new UptoEvmScheme(signer);
  const generated = await scheme.createPaymentPayload(
    2, requirement, { extensions: challenge.extensions }
  );
  return { ...generated, resource: challenge.resource, accepted: requirement };
}
```

Exact signs a transfer authorization for the quoted amount; it is not a manual USDC transfer. Upto signs a witness transfer bounded by the ceiling. Preserve the SDK's generated `extensions`: when the quote advertises EIP-2612 gas sponsoring and allowance is insufficient, the SDK uses `readContract` and the signing handle to include the additional USDC permit. A signing-only adapter that cannot read allowance/nonces may omit that extension and fail on a fresh wallet.

Check the emitted typed data against the approved terms, including the Permit2 spender, the witness payee/facilitator, the token and chain, and expiry. A sponsored USDC allowance permit should be bounded to the needed ceiling, not unlimited. The facilitator submits supported sponsored settlement/setup and pays gas; do not prescribe an ETH top-up automatically. If sponsoring is unavailable and a separate on-chain approval is required, handle it explicitly through the wallet's existing authorization policy.

Keep the signed payload inside the payment process, never in model context or ordinary logs. Save only a non-secret intent/reference, request hash, nonce, expiry, ceiling and reservation state for recovery.

## 4. Submit once on the matching transport

Retry the EXACT original request with its payment payload. Preserve its method, URL, request-body bytes, parameters and projection. A different request needs a fresh quote and budget decision.

HTTP submission (inside the host payment process):

```js
export function submitHttpPayment({ url, exactBody, payment, signal, fetcher = fetch }) {
  return fetcher(url, {
    method: 'POST',
    redirect: 'error',
    headers: {
      'Content-Type': 'application/json',
      'PAYMENT-SIGNATURE': Buffer.from(JSON.stringify(payment)).toString('base64'),
    },
    body: exactBody,
    signal,
  });
}
```

`url` is the validated Airnode endpoint, not an arbitrary provider URL. Read/persist `PAYMENT-RESPONSE` before consuming a potentially large body. Keep the full response and verify its attestation against the original request using this skill's verification flow.

For MCP, use the payment object itself in request metadata, not base64 and not tool arguments:

```js
export function paidMcpRequest({ id, originalArguments, payment }) {
  return {
    jsonrpc: '2.0', id, method: 'tools/call',
    params: {
      name: 'call-operation',
      arguments: originalArguments,
      _meta: { 'x402/payment': payment },
    },
  };
}
```

POST that JSON to the Hub MCP endpoint with both JSON and SSE accepted; read the result's `_meta['x402/payment-response']`. This is a custom payment-aware host call, not the unsigned bundled CLI. Never forward a payment issued for one route to a different transport/resource without a matching quote.

A small authorised paid call using the needed scheme validates the path end-to-end. A successful free call or unsigned quote does not. Exact success does not establish upto success. For a batch job, use a needed call as the first check; do not buy redundant probes. Keep any separate diagnostic outside scored comparisons.

## 5. Classify failure before another signature

- **Unsigned 402 with requirements:** the normal quote; proceed through validation and signing.
- **No wallet, wrong token/chain, insufficient balance or unsupported scheme before dispatch:** fix that specific client setup. No paid request was sent.
- **Permit2 allowance/permit error:** inspect allowance, Base RPC access and whether the SDK preserved the advertised sponsoring extension. Do not switch to a manual USDC transfer.
- **402 after payment was sent, missing settlement, timeout or lost response:** keep the reservation and reconcile. Do not mint fresh signatures in an automatic retry loop.
- **Hub 5xx containing a facilitator 400/402/other rejection:** a failure in the payment-processing path, not the normal quote. Record sanitized stage/status and available non-secret request/transaction identifiers. The outer code alone does not identify whether the cause is client authorization, facilitator configuration/service or settlement. Do not infer that the user's wallet needs funding.
- **Upstream 401/403 after the payment stage:** the listing's provider access is failing; replacing the user's wallet cannot repair provider credentials.
- **Paid upstream success but missing projected field, oversized/lost body or failed verification:** data delivery can fail after charging; retain both outcomes.

On a facilitator-path failure, suspend new purchases on that path before starting more queued tasks. Investigate with read-only evidence first; allow at most one separately recorded, budgeted recovery probe after addressing a plausible cause. Another failed probe leaves the path stopped. Preserve affected attempts rather than replacing them. A skill instruction is not a programmatic circuit breaker: the host runner must enforce this rule.

## 6. Reconcile, then report

Keep exact requests, non-secret authorization records, receipt claims, signed data and confirmed charges linked. Receipts are unsigned: a claimed amount/refusal is not independent proof that a signed ceiling is exhausted. Verify settlement from the matching on-chain transaction/authorization, or establish unused expiry using finalized chain time beyond the deadline and the relevant authorization/nonce state. A quiet wallet balance at one moment is insufficient.

Count confirmed actual charges, including charged failures. Keep uncertain ceilings reserved; unreadable metered cost may settle at the full ceiling. Do not add model token estimates on top of a billed inference charge. If the payer can enforce all outstanding reservations, unrelated healthy operations may proceed within the remaining budget; do not turn every small uncertain charge into a global freeze. A systemic failure on the same path remains stopped regardless of available funds.

Reuse already retained useful data. Report actual USDC charges separately from estimates, outstanding reservations and other services. If blocked, name the exact missing setup or failing payment stage—not “data unavailable” or “agent cannot pay” without explanation.

Use a supervised payment process or a host-supported persistent wallet service. Check whether protected network/wallet access survives a run boundary; a detached worker does not necessarily retain it.

Sources: [Hub payment contract](https://airnodehub-docs.api3.org/airnode/payments), [MCP payment transport](https://airnodehub-docs.api3.org/api-consumers/mcp), [bridge publication status](https://airnodehub-docs.api3.org/api-consumers/npm-package), [published x402 buyer SDK](https://docs.x402.org/getting-started/quickstart-for-buyers).
