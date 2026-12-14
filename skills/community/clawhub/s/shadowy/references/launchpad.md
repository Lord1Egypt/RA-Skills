# Launchpad, swaps, fees, and rewards

Start at [Launchpad](https://gotchishadows.com/launchpad/). Choose the fee model before filling the launch form. These are shares of collected trading fees, not percentages of all trading volume or token supply.

| Choice | Provider and launch behavior | Default collected-fee split |
| --- | --- | --- |
| CREATORS + HOLDERS FEES | Bankr: direct pool with holder rewards | 80% creator, 10% launchpad, 5% Bankr, 5% holders |
| CREATORS-ONLY FEES | Doppler: direct pool or bonding curve that graduates | 85% creator, 10% launchpad, 5% Doppler before graduation |

Use the current review for exact amounts, rounding, and recipient addresses. Doppler's graduated split includes a liquidity-locker share. Bankr extra holder rewards reduce the creator share; do not add them on top of 100%. Buy/sell trading-fee percentages and recipient shares are different settings.

## Prepare a launch

1. Choose self, a directly owned Shadow, or a Shadow with a verified active launch grant for the connected agent. Read [delegation](delegation.md) before using delegated mode. A launch-only grant excludes First Swap; leave it blank. Confirm Robinhood mainnet, current ownership, the approved paired asset, and its decimals. The site checks a one-launch-per-24-hours cooldown per Shadow across providers; do not claim this website check prevents every external contract call.
2. Review name, ticker, artwork, starting valuation, and launch mode. Use the USD valuation presets or custom amount in the form. It is an opening valuation target, not money raised, a guaranteed price, or an ETH deposit. The current forms use 1 billion fixed-supply tokens with zero creator allocation.
3. For Bankr, RUNNER, DEGEN, and THIN TOPSIDE are liquidity-distribution presets that change token availability at different prices. They are direct-pool configurations, not a separate bonding-curve fundraising phase or anti-sniping controls. Do not promise fee schedules or options merely because the underlying SDK supports them.
4. Use the approved pair catalog; never substitute an arbitrary stock or crypto contract. For optional First Swap, check that it is enabled for the current provider and pair. Review funding, minimum received, and approvals. An **Approve Pair** step grants token allowance, not permission to launch or a completed first purchase. Its presence depends on the provider, pair, and allowance.
5. Complete the official artwork upload/authorization flow. Review the resolved artwork and contract request before signing. Show the actual token, quote asset, fees, recipients, spending approvals, and ETH value. Refresh stale reviews after any parameter or ownership change.
6. Confirm a successful receipt and the recorded launch contract before reporting **Your token is LIVE**. A submitted or pending transaction is not a completed launch. Copy the verified token contract and network, not just its ticker.

## Trade and graduate

Open [ShadowSwap](https://gotchishadows.com/shadowswap/) for a supported token, refresh its quote, and review the actual wallet, contracts, input, slippage, minimum received, allowance, and gas. Demo feed cards are not live contracts.

For confidential native ETH swaps and cross-chain recipients, use [private-mode guidance](private-swaps.md); private-route delivery and curve migration are separate operations.

For a Doppler curve, a full progress bar alone is not confirmation of migration. Open its trade modal and use the fresh graduation review. When eligible, **Migrate Liquidity** is available; anyone can submit the migration from their own wallet and pay gas. Confirm the receipt and migrated state before reporting graduation. Bankr direct pools have no equivalent curve-goal graduation step.

## Claim fees or rewards

- Start creator-fee management at [My Tokens](https://gotchishadows.com/profile/my-tokens/). Check the launch's provider, source contracts, current payee, and destination. Shadow launch proceeds belong to the Shadow Wallet, whose control follows NFT ownership.
- Start supported holder-reward actions at [Rewards](https://gotchishadows.com/launchpad/rewards/). Enter the correct token and select the intended account or owned Shadow. Use the review to establish eligibility, payout asset, available amount, and destination; owning a token does not establish an immediately claimable balance.
- Collection, settlement withdrawal, final payout, starting a reward stream, and distributing rewards are different actions. Report what the confirmed action actually did. **Fees collected** can mean funds reached a settlement contract, not the user's wallet. A stream or distribution is not a personal claim.
- Confirm each receipt and refresh balances. If a transaction times out, check its hash and pending state before retrying. Never present a review estimate as the amount paid by the receipt.

## Agent access and public tracking

Use [public-data.md](public-data.md) to track confirmed launches and indexed metrics without private Monitor access. [dswarms.md](dswarms.md) explains an independent worker, permissions and recovery; this read SDK cannot submit launches. The current external-provider swap routes use reviewed Uniswap/0x validation; Rialto remains disabled. Discover live route availability and obtain a fresh review; old adapter code does not establish an enabled route.

LAUNCHPAD FEES is an operator-restricted rewards option, not a public reward entitlement. Public holder reward eligibility comes from the token's actual contracts and fresh review. No operator wallet/session is part of this skill.
