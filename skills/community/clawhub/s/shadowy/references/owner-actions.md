# Owner actions

Use the browser flows below if the connected client has no verified tool for the action. Agent, Quantum Gates, and wallet transfer endpoints are application backends. Preserve their origin, session, and wallet controls. For integration work in the site repository, inspect `web/api/agent.js`, `web/api/quantum.js`, `web/api/wallet-transfer.js`, and the corresponding browser calls for the latest schemas.

## Evolve with Quantum Gates

1. Open [Quantum Gates / Use Your Shadows](https://gotchishadows.com/quantum/#evm) for an actual evolution. Choose a directly owned Shadow to keep and an eligible upgrade. Use the current quote for the trait, number of sacrifices, resulting level, and required ingredients. Use the test planner for a no-burn preview.
2. Review the exact sacrifice IDs and confirm that the connected account directly owns all of them. The rescue review checks ETH and immediate nested Gotchi Shadows. Declare other relevant ERC-20, ERC-721, or ERC-1155 assets using the site's supported flow. Read the rescue destinations in the review and verify that the assets to retain are included. The inventory review can miss deeper nested, staked, or DeFi assets. If the owner needs to preserve all holdings, resolve any unknown or unsupported positions before preparing the burn.
3. Present the survivor, resulting traits and level, sacrifice list, and the permanent burn. The reviewed rescue moves assets to the survivor's wallet before burning. Let the user confirm the reviewed transaction. The chosen Shadow keeps its ID and wallet. After confirmation, check the new traits, lineage, and the balances or ownership of the assets that should have been rescued.

## Use a Shadow Wallet

1. Open [My Shadows](https://gotchishadows.com/profile/), select the Shadow, and confirm its wallet address and current owner. A token-bound wallet's control follows current ownership. Same IDs on different collections or chains identify different assets.
2. For sending, use **Send Tokens** or **Send NFT**. Review the actual asset contract or native ETH, amount or NFT ID, destination, and estimated gas. Keep ERC-20 decimals and ERC-1155 quantities distinct.
3. For swapping, open **Swap Tokens** on that Shadow's card. Check that the reviewed input and output belong to the Shadow Wallet, then review token contracts, amount, minimum received, slippage, and any token approval. Use the wallet selected by the user when swapping from their own account.
4. Let the user approve and sign each reviewed action. Verify the receipt and check the affected balance or owner. For receiving, share the verified Shadow Wallet address together with the network.

For confidential routing or receiving on another supported EVM chain, use [ShadowSwap private mode](private-swaps.md). Its native-ETH funding and provider delivery tracking differ from a single-chain pool swap receipt.

## Register or manage an ERC-8004 identity

1. Open [Agent](https://gotchishadows.com/agent/) and choose a directly owned Shadow. Look up the existing identity before registering. A Shadow token ID is different from an ERC-8004 agent ID.
2. To register or edit, review the name, description, and optional public HTTPS MCP or A2A endpoint URLs. Treat URLs as public metadata. Keep credentials and bearer tokens out of them. To add an endpoint to an existing identity, select its agent ID, preserve its existing fields, update **MCP Endpoint** or **A2A Endpoint**, then choose **Save Profile** and review the update. Open [ERC-8004](https://eips.ethereum.org/EIPS/eip-8004) for the registration format and service descriptors.
3. For wallet linking, use **Verify Shadow Wallet** and its fresh typed-data proof. Review the chain, agent ID, verifying contract, wallet, deadline and scope before the user signs. Linking a wallet in the profile is distinct from authorizing a service to execute transactions.
4. Confirm the receipt, then reread the binding, profile, or wallet assignment. If ownership changed, rebuild the review against the current owner.
