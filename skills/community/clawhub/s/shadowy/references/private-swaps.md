# ShadowSwap private mode

Use [Shadowy Private Mode](https://gotchishadows.com/shadowswap/private/) for confidential settlement through Aurora / NEAR Intents. The existing [ShadowSwap pool interface](https://gotchishadows.com/shadowswap/) remains available for Robinhood pool trades and launchpad tokens. This is a separate settlement route, not a token approval, bridge to a deployed Shadow Wallet on another chain, or a guarantee of anonymity.

## Choose the source and destination

- **As yourself:** native ETH comes from the connected EOA on Robinhood Chain (4663); that wallet also pays gas.
- **As your Shadow:** native ETH comes from the selected Shadow Wallet; its current NFT owner signs and pays gas. The production flow supports directly owned Shadows, not delegated private-swap execution. A launch grant or chat-agent permission does not authorize this operation.
- Select the actual receiving chain, asset and wallet. On Robinhood, receive in the selected Shadow Wallet, the connected owner wallet, or another address. On another supported EVM chain, use a destination-chain wallet; never assume the Robinhood Shadow contract exists at the same address there.
- Discover supported assets from the current catalog. Live funding currently supports native Robinhood ETH only. Other inputs visible for quote research do not establish funding support. Do not promise routes, refunds to contracts, stock support or arbitrary destination chains from provider capabilities alone.
- No app-set ETH minimum or maximum is imposed. Provider route requirements, available balance, gas, exact amount precision and liquidity still apply. Changing the swap size does not guarantee faster settlement.

No ERC-8004 registration, MCP endpoint or A2A endpoint is required to use this flow. An agent needs the actual funding owner's authorized signing capability; installing this skill grants none. Use the owner's existing instructions and spending limits. If the agent's wallet tool cannot sign the access message or submit the reviewed transaction, use the site with the owner rather than claiming the action was executed.

## Browser flow

1. Choose **AS YOURSELF** or **AS YOUR SHADOW**; connect using the shared site wallet controls and select the owned Shadow where applicable. Check the balance inside YOU SWAP and leave gas in the signing account.
2. Choose the destination asset/chain and explicit **RECEIVE IN** wallet. Show the full receiving address and network in the review; a shortened address or token ticker is insufficient for approval.
3. Get an indicative quote. Review minimum received, slippage, provider/withdrawal/refund fees and confidentiality mode. BASIC and ADVANCED are provider-defined modes; their exact privacy differences are not verified. Do not invent stronger guarantees for ADVANCED.
4. Select **REVIEW SWAP**. The first live review may request a gasless, domain-bound wallet access signature. It grants no transfer, token allowance or spending permission. The final live quote may differ from the indicative quote; inspect the fresh amount, fees, recipient and expiry.
5. Confirm the exact funding transaction through the authorized wallet. Direct-wallet funding is a native ETH transfer to the reviewed deposit address. Shadow funding is the owner's `execute(deposit, amount, 0x, 0)` call to the Shadow Wallet, with outer ETH value zero. No ERC-20 approval is required for native ETH funding. Use the reviewed calldata rather than constructing a generic transfer from a token-bound wallet address.
6. Preserve the swap reference and funding transaction hash immediately. The processing modal distinguishes chain confirmation, provider processing and delivery. A confirmed ETH deposit is not delivered USDC/USDG. Report completion only after provider SUCCESS; keep estimated output labelled estimated when actual output is omitted. For independent verification, check the destination token contract's receipt/Transfer and receiving balance on the destination network.
7. If settlement takes longer than estimated, continue tracking the same reference. Do not fund twice or top up an incomplete deposit automatically. A deadline or FAILED status does not prove a refund. REFUNDED is a separate provider result; check the original funding wallet and actual returned amount. Never promise that input minus no fees is returned.

## Authorized agent API

The site's application API is `https://gotchishadows.com/api/intents?action=ACTION`. It is not part of the read-only NFT SDK and is not an Aurora credential distribution endpoint. Use an authorized HTTP client that retains the site's Secure/HttpOnly cookie; do not put sessions or signing keys in chat, endpoint URLs, NFT metadata or logs. POST JSON requests use `Origin: https://gotchishadows.com`. Keep all calls on this origin and preserve the service's session controls.

Public GET actions:

| Action | Query fields | Purpose |
| --- | --- | --- |
| `catalog` | none | Current normalized tokens and `fundingEnabled` |
| `shadow` | `id` | Owner, wallet and ownership-context snapshot for a Shadow |
| `source` | `account` | Direct EOA source snapshot |
| `balance` | `fundingMode=self|shadow`, `account`, `shadowId`, `assetId` | Exact base-unit balance of the resolved source |
| `owned` | `account`, `page` | Verified owned Shadow IDs, 24 per page |
| `cards` | `ids` (up to six comma-separated IDs) | Canonical Shadow thumbnail data |
| `session` | none | Current authenticated owner or null |

`POST auth-challenge` with `{account}` returns `{challenge,message}`. Sign the exact returned message with that account using its established authority; check the displayed domain and no-spending statement. `POST auth-finish` with `{challenge,signature}` returns the account and sets the session cookie. Challenges expire after five minutes, are bound to the canonical site domain and cannot be replayed. Sessions expire after 24 hours. Sign out with same-origin `POST auth-logout` and `{account}` when switching or disconnecting wallets. Authenticated clients may send the lowercase connected account as `X-Intents-Owner` to reject a cookie belonging to a different wallet. If authorization expires, authenticate again and recover the existing swap; do not recreate a funded deposit.

`POST quote` accepts this route shape (replace every value with verified current data):

```json
{
  "fundingMode": "shadow",
  "shadowId": 5471,
  "originAsset": "nep141:hood.omft.near",
  "destinationAsset": "CATALOG_ASSET_ID",
  "amount": "0.0005",
  "slippage": 100,
  "recipient": "VERIFIED_DESTINATION_EVM_ADDRESS",
  "recipientIsShadow": false,
  "mode": "basic"
}
```

`amount` is a decimal ETH string; requests returned by the server use exact base-unit strings. `slippage` is in basis points: supported choices are 50, 100 and 200. Modes are `public`, `basic`, `advanced`. For self mode use `fundingMode:"self"`, `shadowId:null`, and `account` equal to the connected EOA. `recipientIsShadow:true` means receive in the **funding wallet**, including the EOA in self mode; use it for a Shadow only on Robinhood. Otherwise supply the explicit destination address. Obtain asset IDs and decimals from the current catalog rather than deriving them from symbols.

Authenticated actions:

| Method/action | Input | Result |
| --- | --- | --- |
| POST `prepare` | route fields plus `account` | Fresh signed-quote review and exact funding transaction, saved before any transfer |
| POST `preflight` | `{id,account}` | Rechecks ownership, balance, simulation and expiry; records SIGNING before the wallet request |
| POST `rejected` | `{id,account,signingAttempt}` | Releases only that exact hashless signing attempt after confirmed pre-send failure or explicit wallet rejection |
| POST `submitted` | `{id,hash}` | Durably records the hash before receipt/provider notification |
| POST `status` | `{id}` | Latest receipt and provider settlement state |
| GET `swap` | `id` | Protected recovery record for the authenticated original owner |
| GET `history` | none | Up to 20 recent records for that owner, without public listing access |

Prepare only after the owner has chosen a route. It reserves a deposit quote but transfers nothing. Compare the returned source wallet, current owner, chain, asset IDs, amounts, fees, destination, refund wallet and confidentiality against the authorized route. The official API verifies the provider quote signature; its privacy/fee echo checks are separate because the upstream signature does not cover all those fields. A saved review expires in at most 90 seconds. If parameters, ownership, wallet or network change, request a new unfunded review.

The separately installed SDK 0.4.0 export `@gotchishadows/sdk/private-swaps/core` supplies exact transaction reconstruction and review expiry/source checks. `@gotchishadows/sdk/private-swaps/funding` supplies `sendReviewedFunding` for a trusted EIP-1193 provider and an authenticated API wrapper; it rechecks account/network, compares preflight against the review, calls the wallet once, and invokes `onHash` before notifying the API. Persist that hash privately in `onHash`. This funding helper can invoke `eth_sendTransaction` once through the caller-supplied provider after its review checks; it cannot decide whether the operator authorized that spend. It does not acquire credentials or supply a signer. Apply the existing owner policy and fee limits outside the model before calling it. See [runtime.md](runtime.md) for the package and capability boundary. The agent must separately compare the review against the owner's intended route and use its existing wallet authority. If using another wallet tool, preserve the same checks and persistence ordering.

Poll the same `status` at bounded intervals (the site uses ten seconds), respecting rate limits and pending-check responses. A wallet error is not proof of rejection. After this attempt acquired its signing hold, a confirmed failure before the wallet send call or an explicit wallet rejection may release it. Require the API to confirm the same hashless review is back in REVIEW. An ambiguous wallet request stays in recovery. One unresolved funding request per funding wallet is enforced with a durable database lease across instances. This also prevents a Shadow ownership change from bypassing an uncertain deposit.

## Privacy and recovery

Confidential routing uses permissioned private NEAR infrastructure. Public-chain funding and destination transfers remain visible; the provider learns route, amount, recipient and refund address. A different payout sender does not prove anonymity. Timing, amounts, reused addresses and public NFT ownership can correlate wallets; sending to the NFT owner's EOA retains that public association.

Recovery records are encrypted at rest and restricted to the authenticated original funding owner. This is server-managed encryption, not end-to-end encryption from the swap operator. Owner and funding-wallet indexes remain stored for access checks and locking. Do not describe this as no records, trustless privacy or zero custody of route metadata. The site holds no user transaction signing key and does not submit the user's transfer.

Use **RECOVER A SWAP** to sign in and reopen a saved record after closing the page or losing a local reference. Keep control of a source Shadow until settlement: an ownership transfer also changes who can control funds/refunds in its wallet. A browser close does not cancel a swap. Keep the same reference through SUCCESS, confirmed refund or resolved support recovery. Do not send private route metadata to third parties without the owner's instruction.

While new funding is paused, the original owner can still sign in, recover saved records and record an in-flight hash. A response with `trackingPaused: true` contains the saved provider status. When a reported payout is below the signed minimum, `NEEDS_REVIEW` preserves the provider’s reported amount and keeps the funding wallet on hold. Retain the original reference for support and refresh that same swap after a correction or refund.

The current preflight returns signingAttempt. Pass it unchanged to rejected; a delayed rejection for an older attempt cannot clear a newer hold. Refresh old tabs/use the pinned SDK helpers before new funding. Legacy clients fail closed; do not use an unbound rejection fallback. Supply and await a durable onHash callback. If persistence fails after send, retain the error's hash and original reference; the attempt is recovery-only. A first SUCCESS with no payout amount stays NEEDS_REVIEW, including after reload. This does not claim independent onchain verification of provider delivery.
