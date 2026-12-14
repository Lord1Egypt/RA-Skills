# Safe use and on-chain verification

Verify the network, deployment addresses and contract source before preparing transactions. Inspect current balances, card ownership, orders and pending requests, then check the transaction target, amounts, fees and gas in the wallet before signing. Never share private keys, seed phrases or passwords.

CELERY gameplay uses the Gateway allowance. When it is insufficient, this client prepares an approval for the payment amount, potentially after a separate reset of an existing nonzero allowance. Verify the spender and amount in the wallet, confirm each receipt and reprepare; a changed quote may need another authorization and gas. A sufficient existing allowance is reused, including an unlimited approval from an older client or an explicit wallet action. Existing approvals do not change automatically and can outlive a planner budget or Gateway upgrade. Review and revoke any unwanted allowance separately with `approveToken` (`asset: "celery"`, `spender: "gateway"`, `amountUnits: "0"`) or in the wallet. Even a finite unspent allowance is exposed to Gateway upgrades. The independent CELERY market uses a separate approval. Listing an NFT authorizes a sale on the listed terms until it expires or is cancelled; revoking an NFT approval does not cancel the listing.

## Set or revoke a specific Gateway allowance

To set a limit explicitly, first inspect `account.celeryGateway.allowance`, obtain the wallet owner's choice of amount, and use `prepare` with `approveToken`. From the downloaded client directory in [quickstart](quickstart.md), replace both placeholders with the public wallet address and the approved nonnegative **integer in raw CELERY units**, respectively:

```bash
node agent.mjs prepare '{"baseUrl":"https://app.celery.trade","from":"YOUR_PUBLIC_WALLET_ADDRESS","operation":"approveToken","asset":"celery","spender":"gateway","amountUnits":"USER_APPROVED_RAW_UNITS"}'
```

`amountUnits` is not a BNB amount; use `"0"` to revoke the Gateway allowance. When replacing a nonzero allowance with another nonzero amount, the plan may first require an approval of zero. Review and authorize only the first actionable step, verify its successful receipt, then reprepare the same operation and repeat for any remaining step. A failed or unconfirmed approval is not permission to proceed. After approval, reprepare the intended gameplay action against a fresh quote and obtain separate authorization; a changed quote or inadequate allowance can require another finite approval. Old clients or the website's explicit unlimited option can behave differently, and sufficient old unlimited approvals remain active until separately revoked.

Before each wallet confirmation, compare the chain, signer, target, calldata, native value and token allowance changes with what the user approved. Simulation is a snapshot, not a guarantee of later execution; a planner's spending budget does not cap an existing reusable allowance.

## Queued settlement

Draws, reforges, upgrades, fusions and wheel spins commit to a future block and settle in a later transaction. The legacy queue allows anyone to trigger settlement. After the planned restricted upgrade, only the configured keeper can trigger it; if the keeper is unavailable, requests wait. Wheel jobs settle in FIFO order. A queued request cannot be refunded or rerolled. Verify its target block, status and receipt before taking another action.

Block producers can influence future block hashes. On Random implementations supporting selected entropy, the authorized recorder can observe candidate blocks and choose when to record, which can influence the result; legacy implementations can permit anyone, while the planned restriction limits recording to keeper or queue; the initial block is only the earliest eligible block. Older implementations use its fixed hash and can require historical recovery. The queue also depends on a caller, gas and an available RPC; delays can prevent immediate settlement. Follow [draws, probabilities and fairness](randomness-and-odds.md) and wait for appropriate chain confirmations.

## Upgradeable NFT attributes

Read traits through `nft.getToken`. For additional fields, use `inspect` with `includeAttributes:true` and explicit token IDs. A changed attribute or revision can invalidate a market listing or offer; inspect the card and quote again before submitting a transaction.

## Governance and upgrades

Core assets, rules, gameplay ledgers and the shared random queue use upgradeable proxies. Governance and waiting periods depend on the deployed manager and module implementations. The recorded BSC deployment used a seven-day CoreUpgradeManager delay and separate GameAttributes, Celery Gateway and GameInvites governance; a proposed manager upgrade can change these rules only after it is executed. Inspect live proposals, implementations, ownership, permissions, pending queues and locks before relying on an upgrade. Upgrades can change assets, custody, rewards and the effect of existing approvals.

The NFT's non-upgradeable ControllerGuard binds controller changes to the NFT. A matching code hash does not establish the safety of the deployment or future governance. Verify the relevant owners, bindings and delayed proposals. Changes affecting NFT attributes or rules can invalidate market revisions; outstanding offers may need cancellation to recover escrow.

## Claims and recovery

A failed BNB market payout or refund may remain available through `claimNative`; a configured secondary fee recipient uses the separate Gateway `claimGatewayNative`. Use the original recipient wallet, verify the destination and review the receipt. For a CELERY market order, cancel it through its original market address and claim any pending proceeds.

Direct CELERY transfers to gameplay contract addresses do not create an order, payment or prize-pool credit. Use the appropriate prepared operation. If an action is paused or fails, inspect the current state before retrying and do not submit a duplicate transaction while the previous result is unknown.
