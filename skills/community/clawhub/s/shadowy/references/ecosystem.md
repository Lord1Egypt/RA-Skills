# Explore Gotchi Shadows

The collection lives on Robinhood Chain mainnet (chain ID 4663). The deployed collection is `0xd3aa6c13bd3a53e1dd562bbb0f819c496761fe9f`. Cross-check it against the [release manifest](https://gotchishadows.com/data/release.json) before relying on live state.

| Task | Official page |
| --- | --- |
| Learn the ecosystem and watch demos | [Wiki](https://gotchishadows.com/wiki/#chapters) |
| Browse current art, traits, rarity, and listings | [Collection](https://gotchishadows.com/collection/) |
| Explore evolved Shadows and sacrifice lineage | [Evolved](https://gotchishadows.com/evolved/) |
| Inspect your Shadows and open their wallets | [My Shadows](https://gotchishadows.com/profile/) |
| Experiment with traits and export artwork | [Builder](https://gotchishadows.com/builder/) |
| Arrange owned Shadows in a grid or banner and export SVG, PNG, or GIF | [Maker](https://gotchishadows.com/maker/) |
| Bring in owned or guest Shadows, pan, zoom, and inspect them | [Playground](https://gotchishadows.com/playground/) |
| Choose a provider and launch as yourself or a Shadow; see [launch workflows](launchpad.md) | [Launchpad](https://gotchishadows.com/launchpad/) |
| Review tokens launched by your wallet or the Shadow Wallets you currently control | [My Tokens](https://gotchishadows.com/profile/my-tokens/) |
| Get a live quote and swap supported tokens | [ShadowSwap](https://gotchishadows.com/shadowswap/) |
| Review holder rewards and supported reward actions | [Rewards](https://gotchishadows.com/launchpad/rewards/) |
| Review scoped agent permissions for a Shadow Wallet | [Delegate](https://gotchishadows.com/delegate/) |
| Build with the read-only collection SDK | [SDK](https://gotchishadows.com/sdk/) |
| Check Token Mint availability | Currently disabled; do not initiate a commitment workflow. |
| Inspect the published contracts and collection mechanics | [Code](https://gotchishadows.com/code/) |

For NFT buying and selling, follow the [OpenSea workflow](opensea.md). Discovery reads are not purchase or listing execution.

## Read current state

Use the official origin `https://gotchishadows.com`. These GET paths are read-only. Substitute a validated numeric Shadow ID or public address.

| Path | Use |
| --- | --- |
| `/api/shadows?action=state` | Check chain, collection, and collection state. |
| `/api/shadows?action=token&id=5471` | Read a Shadow's token details, owner, and metadata. |
| `/api/shadows?action=lineage&id=5471` | Inspect the evolution and sacrifice tree. |
| `/api/shadows?action=holdings&id=5471` | Inspect balances and indexed assets for the Shadow Wallet. |
| `/api/profile?address=<address>&page=1` | Inspect paginated ownership for the public address. |

Honour `Retry-After` and distinguish an unavailable read from a zero balance or empty inventory. Holdings can set `tokensUnavailable`, `nftsUnavailable`, `tokensMore`, or `nftsMore`. A `null` balance is unknown. These public reads may be cached, so use the action review to confirm current ownership and asset checks before a sacrifice. State the block when comparing results where one is provided.

Launchpad and ShadowSwap are public pages; Token Mint is currently disabled. A public page does not imply every action is enabled: check the current configuration and review. The Live Feed can show labeled demo cards if there are no live results or the live data is unavailable. For a real token, verify its contract and status before quoting or preparing any transaction. Start creator-fee claims or recipient management from My Tokens and consult its current review for authority, fee sources, and destination.
