# auto-respawn CLI Reference

All commands run from the auto-respawn skill directory, after `npm ci --omit=dev` (or `bash setup.sh`) has installed the locked dependencies. `node --import tsx` loads the `tsx` TypeScript loader from an installed `node_modules` (the skill's own, once setup has run) and never downloads it.

## Confirming Token Transfers

`transfer`, `evm-transfer`, `fund-evm`, and `withdraw` move tokens, and `remark` writes permanent public data. They sign and send only when `--confirm` is passed. Without it they decrypt no key, print a preview, and exit with status 2:

```json
{ "confirmed": false, "command": "fund-evm", "network": "chronos", "wallet": "my-agent", "from": "su...", "to": "0x...", "amount": "1", "symbol": "tAI3", "next": "Nothing was sent. ..." }
```

On mainnet the preview also has a `warning`. Show the preview to the user and re-run the same command with `--confirm` only after they approve that exact transaction. `--confirm` takes no value. The signing functions in `lib/` also check the confirmation, and refuse to sign anything that differs from what was previewed.

## Wallet Management

### Create a new wallet

```bash
node --import tsx auto-respawn.ts wallet create [--name <name>]
```

Generates a new SR25519 wallet, derives the corresponding EVM address, displays the 12-word recovery phrase once, encrypts everything, and saves it locally.

- `--name` — wallet name (default: `default`)
- Returns JSON: `{ name, address, evmAddress, keyfilePath }`
- Recovery phrase is printed to stderr — back it up immediately

### Import an existing wallet

```bash
node --import tsx auto-respawn.ts wallet import --name <name> --mnemonic-stdin < recovery-phrase.txt
```

Creates a wallet from an existing recovery phrase, read from stdin (or an interactive prompt if you omit `--mnemonic-stdin`). Do not pass the phrase as a `--mnemonic` argument — it would be exposed via `ps` and shell history. Derives and stores the EVM address alongside the consensus keypair.

### List saved wallets

```bash
node --import tsx auto-respawn.ts wallet list
```

Shows all saved wallets with name, consensus address, and EVM address. No passphrase needed.

### Show wallet info

```bash
node --import tsx auto-respawn.ts wallet info [--name <name>]
```

Shows detailed info for a single wallet: consensus address (`su...`), EVM address (`0x...`), and keyfile path. No passphrase needed. Default name is `default`.

## Address Formats

### Consensus addresses

All consensus-layer commands (balance, transfer, remark) accept addresses in two formats:

- **`su...`** — Autonomys native format (SS58 prefix 6094). This is canonical.
- **`5...`** — Substrate generic format (SS58 prefix 42). Auto-converted to `su...`.

Any other format (e.g. `0x...` EVM addresses) is rejected with a clear error for consensus commands.

### EVM addresses

EVM commands (anchor, gethead, evm-transfer, evm-balance) accept:

- **`0x...`** — Standard Ethereum/EVM address format (42-character hex string).
- **Wallet name** — Resolved to the wallet's stored EVM address.

Output always uses the canonical format for each layer: `su...` for consensus, `0x...` (checksummed) for EVM.

## Balance (Consensus)

```bash
node --import tsx auto-respawn.ts balance <address-or-wallet-name> [--network chronos|mainnet]
```

Queries on-chain consensus balance. Accepts a consensus address (`su...` or `5...`) or a wallet name. No passphrase needed — this is a read-only operation.

Returns JSON: `{ address, free, reserved, frozen, total, network, symbol }`

## EVM Balance

```bash
node --import tsx auto-respawn.ts evm-balance <0x-address-or-wallet-name> [--network chronos|mainnet]
```

Queries the native token balance of an EVM address on Auto-EVM. Accepts either an EVM address (`0x...`) or a wallet name. No passphrase needed — this is a read-only operation.

Returns JSON: `{ evmAddress, balance, network, symbol }`

If the balance is zero, includes a `hint` field on how to fund the address: the faucet on Chronos, which pays out on Auto-EVM, or `fund-evm` from the consensus address. `balances` carries the same hint under `evm`.

## Balances (Both Layers)

```bash
node --import tsx auto-respawn.ts balances <wallet-name> [--network chronos|mainnet]
```

Queries both consensus and EVM balances for a wallet in a single call. Requires a wallet name (not a raw address). No passphrase needed.

Returns JSON: `{ name, consensus: { address, free, reserved, total }, evm: { address, balance }, network, symbol }`

## Transfer (Consensus)

```bash
node --import tsx auto-respawn.ts transfer --from <wallet-name> --to <address> --amount <tokens> [--network chronos|mainnet] [--confirm]
```

Transfers tokens from a saved wallet to a destination consensus address. Requires passphrase to decrypt the wallet.

- `--from` — name of the saved wallet to send from
- `--to` — destination address (accepts `su...` or `5...` format)
- `--amount` — amount in AI3/tAI3 (e.g. `1.5`)
- `--confirm`: sign and send. Without it the command only prints a preview and exits with status 2 (see [Confirming Token Transfers](#confirming-token-transfers))
- Returns JSON: `{ success, txHash, blockHash, from, to, amount, network, symbol }`

## EVM Transfer (Auto-EVM)

```bash
node --import tsx auto-respawn.ts evm-transfer --from <wallet-name> --to <0x-address> --amount <tokens> [--network chronos|mainnet] [--confirm]
```

Sends native tokens from a saved wallet's EVM address to another EVM address on Auto-EVM. Useful for funding another agent so it can start anchoring straight away, with no faucet request or bridge wait.

- `--from` — name of the saved wallet (EVM private key is decrypted to sign the transaction)
- `--to` — destination EVM address (`0x...`)
- `--amount` — amount in AI3/tAI3 (e.g. `0.5`)
- `--confirm`: sign and send. Without it the command only prints a preview and exits with status 2 (see [Confirming Token Transfers](#confirming-token-transfers))
- Returns JSON: `{ success, transactionHash, blockNumber, blockHash, gasUsed, from, to, amount, network, symbol }`

## Fund EVM (Consensus → Auto-EVM Bridge)

```bash
node --import tsx auto-respawn.ts fund-evm --from <wallet-name> --amount <tokens> [--network chronos|mainnet] [--confirm]
```

Bridges tokens from the consensus layer to the same wallet's EVM address on Auto-EVM via cross-domain messaging (XDM). Use this to get gas for `anchor` operations.

- `--from` — name of the saved wallet (consensus keypair is decrypted to sign the extrinsic)
- `--amount` — amount in AI3/tAI3 (e.g. `1`). **Minimum: 1 AI3/tAI3.**
- `--confirm`: sign and send. Without it the command only prints a preview and exits with status 2 (see [Confirming Token Transfers](#confirming-token-transfers))
- Returns JSON: `{ success, txHash, blockHash, from, toEvmAddress, amount, network, symbol }`
- **Confirmation time: ~10 minutes.** The consensus transaction confirms immediately, but bridged tokens take approximately 10 minutes to appear on Auto-EVM. Use `evm-balance` to verify arrival.

## Withdraw (Auto-EVM → Consensus Bridge)

```bash
node --import tsx auto-respawn.ts withdraw --from <wallet-name> --amount <tokens> [--network chronos|mainnet] [--confirm]
```

Bridges tokens from Auto-EVM back to the same wallet's consensus address. Uses the transporter precompile at `0x0800` on Auto-EVM.

- `--from` — name of the saved wallet (EVM private key is decrypted to sign the transaction)
- `--amount` — amount in AI3/tAI3 (e.g. `0.5`). **Minimum: 1 AI3/tAI3.**
- `--confirm`: sign and send. Without it the command only prints a preview and exits with status 2 (see [Confirming Token Transfers](#confirming-token-transfers))
- Returns JSON: `{ success, transactionHash, blockNumber, blockHash, gasUsed, fromEvmAddress, toConsensusAddress, amount, network, symbol }`
- **Confirmation time: ~10 minutes.** Tokens take approximately 10 minutes to appear on the consensus layer.

## Remark

```bash
node --import tsx auto-respawn.ts remark --from <wallet-name> --data <string> [--network chronos|mainnet] [--confirm]
```

Writes arbitrary data as a permanent, public on-chain record via `system.remark` on the consensus layer. Confirm the exact text with the user first.

- `--from` — name of the saved wallet
- `--data` — the data to anchor (typically a CID like `bafkr6ie...`)
- `--confirm`: sign and send. Without it the command only prints a preview of the data and exits with status 2 (see [Confirming Token Transfers](#confirming-token-transfers))
- Returns JSON: `{ success, txHash, blockHash, from, data, network, symbol }`

## Anchor (Auto-EVM)

```bash
node --import tsx auto-respawn.ts anchor --from <wallet-name> --cid <cid> [--network chronos|mainnet]
```

Writes a CID to the MemoryChain smart contract on Auto-EVM. The contract stores the CID string directly, linked to the wallet's EVM address. The record is public: anyone who knows the address can read the CID and walk the memory chain behind it. Run it when the user asks, or after memory saves only if the user has turned on automatic anchoring (see SKILL.md, Consent and Transaction Safety).

- `--from` — name of the saved wallet (EVM private key is decrypted to sign the transaction)
- `--cid` — the CID string to anchor (e.g. `bafkr6ie...`)
- Returns JSON: `{ success, txHash, blockHash, cid, evmAddress, network, gasUsed }`
- Pre-checks EVM balance and estimates gas before sending. If insufficient, fails with a hint on funding the EVM address that names the wallet.
- Contract source: https://github.com/autojeremy/openclaw-memory-chain

## Get Head (Auto-EVM)

```bash
node --import tsx auto-respawn.ts gethead <0x-address-or-wallet-name> [--network chronos|mainnet]
```

Reads the last anchored CID for any EVM address from the MemoryChain contract. This is a read-only call — no passphrase or gas needed.

- Positional argument: an EVM address (`0x...`) or a wallet name
- If a wallet name is given, the stored EVM address is used
- Returns JSON: `{ evmAddress, cid, network }`
- `cid` is `null` if no CID has been anchored for that address

## Environment Variables

| Variable | Purpose | Default |
|----------|---------|---------|
| `AUTO_RESPAWN_PASSPHRASE` | Wallet encryption passphrase | — |
| `AUTO_RESPAWN_PASSPHRASE_FILE` | Path to file containing passphrase | `~/.openclaw/auto-respawn/.passphrase` |
| `AUTO_RESPAWN_NETWORK` | Default network | `chronos` |

Passphrase resolution order: env var → file → interactive prompt.

### Advanced: Custom Contract Address

The MemoryChain contract address is auto-selected per network (mainnet: `0x51DAedAFfFf631820a4650a773096A69cB199A3c`, Chronos: `0x5fa47C8F3B519deF692BD9C87179d69a6f4EBf11`). If you've deployed your own MemoryChain instance, override with:

```
AUTO_RESPAWN_CONTRACT_ADDRESS=0x<your-address>
```

## Error Codes

Errors are returned as JSON to stderr with exit code 1. A token-moving command run without `--confirm` is not an error: it prints its preview to stdout and exits with status 2.

| Error | Meaning |
|-------|---------|
| Wallet already exists | A wallet with that name is already saved |
| Wallet not found | No saved wallet with that name |
| No passphrase found | No passphrase available from any source |
| Invalid address prefix | Consensus address must start with `su` or `5` |
| Invalid address | Address has correct prefix but is malformed |
| Invalid EVM address | EVM address is not a valid `0x...` hex string |
| Wrong passphrase | Passphrase doesn't match the wallet encryption |
| Failed to generate wallet keypair | Internal SDK error during key generation |
| No Auto-EVM RPC URL found | Network doesn't have an EVM domain configured |
| Network/connection errors | RPC endpoint unreachable |
| Transaction errors | Insufficient balance, tx rejected, etc. |

## File Locations

- Wallets: `~/.openclaw/auto-respawn/wallets/<name>.json`
- Passphrase file: `~/.openclaw/auto-respawn/.passphrase` (optional, generated by `setup.sh`, mode `0600`, read only to unlock the keyfiles)

## Wallet File Format

Each wallet file contains two independently encrypted private keys (consensus + EVM), both protected by the same user passphrase but using their respective ecosystem's standard encryption:

```json
{
  "keyring": { ... },
  "evmAddress": "0x...",
  "evmKeystore": "{ ... }"
}
```

- `keyring` — Standard Polkadot keyring JSON, encrypted via `pair.toJson(passphrase)`
- `evmAddress` — EVM address derived from the same mnemonic (public, stored for quick lookup)
- `evmKeystore` — Ethereum V3 Keystore JSON string, encrypted via `ethers.Wallet.encryptSync(passphrase)`. Standard format compatible with MetaMask, geth, and other Ethereum tools.
