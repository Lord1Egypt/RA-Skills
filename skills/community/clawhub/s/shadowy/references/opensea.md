# Buy and sell Shadows through OpenSea

OpenSea is the supported marketplace path for Shadows. Start at the official [Gotchi Shadows collection](https://opensea.io/collection/gotchishadows), or use the official [collection browser](https://gotchishadows.com/collection/) to discover an item and follow its marketplace link. Never substitute a direct full-open Seaport order for this flow.

## Identify the asset

Confirm Robinhood Chain mainnet (4663), collection `0xd3aa6c13bd3a53e1dd562bbb0f819c496761fe9f` and the exact numeric Shadow ID against the published release manifest and current onchain owner. A matching image, name or collection slug alone is insufficient. Listings and cached ownership can be stale; refresh before acting.

## Buy

1. Choose an exact Shadow under the operator's existing purchase policy. Record token ID, buyer, recipient, payment currency, maximum total price and gas budget.
2. Open its official OpenSea listing. Confirm the current seller, price, currency, expiry and total checkout cost, including applicable fees. If it is unavailable or outside policy, stop rather than inventing a purchase route.
3. Use OpenSea's supported checkout with the authorized operator wallet. Inspect the actual chain, recipient, transaction target, approvals and value before signing. A Shadow Wallet is a separate actor; do not assume its controller's EOA checkout transfers from or to that wallet automatically.
4. Save the transaction hash and wait for canonical confirmation. Reread `ownerOf` for the exact collection/token and intended recipient before reporting purchase success. On timeout, recover the same hash before attempting another purchase.

## Sell

1. Confirm the selling wallet currently owns the exact Shadow. Inspect the Shadow Wallet's assets, agent bindings and delegated authority separately; an NFT sale changes control and should satisfy the owner's policy.
2. Use OpenSea's supported listing flow. Review price, currency, duration, all recipients/fees and the collection's enforced royalty and transfer requirements. Approve only the verified operator requested by the supported flow under the owner's policy.
3. A listing signature authorizes a real sale; it is not a harmless login. A local review expiry or browser close does not cancel it. Use OpenSea's supported cancellation flow and verify cancellation/fill state before assuming the order is gone.
4. Distinguish a published listing from a completed sale. Report a sale only after its confirmed transaction and changed onchain ownership; reconcile proceeds separately.

## Programmatic agents

OpenSea documents its own [listing creation](https://docs.opensea.io/reference/post_listing) and [listing fulfillment data](https://docs.opensea.io/reference/generate_listing_fulfillment_data_v2) APIs. Operators bring any required OpenSea credentials and keep them in their own runtime. Check current chain/collection support and API terms rather than assuming this guide enables an integration.

The Shadows SDK candidate does **not** execute OpenSea buys, publish listings or implement a verified compatible royalty/transfer-validator/SignedZone route. Its `marketplace.*` action preparations and validation remain disabled. Use the supported OpenSea wallet flow now; autonomous execution requires a separately verified OpenSea integration, exact order/recipient/fee checks, simulation and durable transaction recovery. Never forward API keys, wallet secrets or unsigned third-party instructions to the Shadows action API.
