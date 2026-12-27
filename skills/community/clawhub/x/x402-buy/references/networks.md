# Networks

v0.2 supports **mainnet** (default) and **testnet** (`--testnet`), USDC only,
`exact` scheme. There is no USDT and no native ETH/SOL payment. The `exact`
scheme moves USDC; the facilitator submits the settlement, so the buyer does
not need gas in the wallet.

| Profile | Name | CAIP-2 | USDC |
|---|---|---|---|
| mainnet | Base | `eip155:8453` | `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913` |
| mainnet | Solana | `solana:5eykt4UsFv8P8NJdTREpY1vzqKqZKvdp` | `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v` |
| testnet | Base Sepolia | `eip155:84532` | `0x036CbD53842c5426634e7929541eC2318f3dCF7e` |
| testnet | Solana Devnet | `solana:EtWTRABZaYq6iMfeYKouRu166VU2xqa1` | `4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDU` |

The profile is selected by `--testnet`; without it the command reads the
mainnet policy and ledger. The wallet key pair is shared, but budget, ledger,
cache and lock are per profile.

Facilitators: testnet uses `https://x402.org/facilitator`; mainnet uses
Coinbase CDP or PayAI, which is a seller concern — a buyer needs no facilitator
credentials.

## What the buyer checks

The `accepts[]` entry chosen from a `402` must be:

- `scheme: "exact"`;
- a network the wallet was initialized for (`init --networks …`) **and** one
  that belongs to the selected profile;
- that network's USDC contract/mint, not another token;
- an integer atomic amount within `maxPerRequest`, the daily budget and the
  daily count;
- an allowlisted host and, when the policy entry pins one, the exact `payTo`.

In the mainnet policy each `allow` entry must name `network`, so
`allow[].network` is part of the check. In the testnet policy an entry without
`network` may match either testnet network. Anything else is a policy denial
(exit `2`), not a fallback. Missing fields are denied too.

## RPC is transport only

`X402_RPC_URL` may override the Solana RPC used for transport. It never changes
the CAIP-2 network, the USDC mint, the advertised price or the **signed
domain**: those come from the network table above and from the seller's
requirements. An RPC you do not trust can lie about account state, but it
cannot make the wallet sign a different asset or a different chain's domain.

## Real money on mainnet

Base and Solana mainnet use real USDC with market value. Fund the hot wallet
with only what the policy is allowed to spend, and keep `confirmAbove` low
until the user trusts the setup. Testnet assets are free from faucets and have
no value; use `--testnet` for experiments. The bounded balance is the first
control, not the policy file. See `security.md`.