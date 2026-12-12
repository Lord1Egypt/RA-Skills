---
name: kasnet-wallet
description: "Use KasNetWallet 0.12.1 on this PC to check a Kaspa balance, send KAS, read fees and network status, create or import a wallet, unlock it, sign a personal message, anchor a content hash, and look up a transaction. For a TuweIssue pro issue, read this skill together with tuwe-issue and return the mainnet address, the signature, and any anchor txid. Use when the user asks for a Kaspa wallet, a balance, a transfer, a payment link, a wallet signature, an anchor, TuweIssue pro, 专业版, or runs /kasnet-wallet. Do not use for TuweZip packing, a .kas payment archive, tuwe_issue, or tuwe_pay_extract."
when-to-use: "Kaspa wallet, balance, send, receive, wallet signature, anchor, TuweIssue pro, pro plan, 专业版, 专业版发行, /kasnet-wallet"
compatibility: "Requires Windows and KasNetWallet 0.12.1. The CLI is KasNetWallet.Cli. The password comes only from the environment variable KASNET_WALLET_PASSWORD."
---

# KasNetWallet

Use KasNetWallet 0.12.1. The program repository is https://github.com/lifeme2027/KasNetWallet. Run `KasNetWallet.Cli`. On Windows the file name is `KasNetWallet.Cli.exe`.

Use the copy that is already on PATH. When it is missing, check out that repository at tag `v0.12.1` and run `dotnet build src/KasNetWallet.Cli/KasNetWallet.Cli.csproj -c Release`. The built file is `src/KasNetWallet.Cli/bin/Release/net8.0/KasNetWallet.Cli.exe` inside the checkout. If that project is not in the checkout, stop and tell the user the checkout is not tag v0.12.1.

The keystore is in `%APPDATA%\KasNetWallet`. The password comes only from the environment variable `KASNET_WALLET_PASSWORD` that is already set for the process. Do not put a password, a private key, or a recovery phrase into a command argument, a repository, a log, or a reply. The default network is mainnet. `KASNET_NETWORK=testnet-10` or `--network` selects the test network. `KASNET_RPC_URL` selects the node.

Every command prints JSON. Amounts are in KAS. 1 KAS = 100000000 sompi.

- `status --json` returns the address, whether a keystore exists, and whether `session` is still inside the ten-minute unlock.
- `unlock` opens the keystore with the password and keeps it for ten minutes. `sign`, `send`, and `anchor` reuse it in that window.
- `lock` closes that unlock.
- `generate-mnemonic` creates 24 words and does not write a keystore. Show the words once when the user asks to see them.
- `create` writes a new mainnet keystore. Stop when a wallet already exists. Show the recovery phrase from the JSON once and ask the user to back it up.
- `import --mnemonic-file <path>` imports 12 or 24 words from a file. Do not repeat those words in the reply.
- `balance` or `balance <address>` returns `address`, `balance`, `sompi`, and `network`.
- `info` returns the node address, `blocks` (virtual DAA), `synced`, and `version`.
- `fees` returns `low`, `economic`, and `priority`.
- `uri`, or `uri <address> <amount> <label>`, returns a `kaspa:` payment link.
- `sign --message-file <path>` or `sign --stdin` signs the personal message. A file and standard input drop a UTF-8 BOM only. Do not drop a trailing newline. Give the signature only to the call that asked for it.
- `anchor <64-hex content hash>` sends a payment to this wallet's own address. The payload is `TUWE1:` plus that hash. The JSON `amount` is the sum that leaves the wallet. On the current mainnet that is about 0.21 KAS, plus the fee. Run it only after the user names this hash and agrees to the spend.
- `tx <txid>` returns `found`, `confirmed`, `payload`, `from`, and `outputs`.
- `send <address> <amount or max>` can add `priority`. Run it only when the user names the address and the amount. On a fee warning, show the warning and add `--accept-warnings` only after the user accepts it. Treat an `anchor` warning the same way.

On `STORAGE_MASS_EXCEEDED`, send `max` to the user's own address to merge UTXOs, then retry. On `INSUFFICIENT_FUNDS`, check the balance. On `RPC_TIMEOUT`, retry or change the node. A transaction can be viewed at `https://explorer.kaspa.org/txs/{txid}`.

## With tuwe-issue

When the user wants a TuweIssue pro issue, use this skill together with `tuwe-issue`. Read that skill before you act. This skill does not call `https://base.tuwe.com` and does not store the member token. Use `tuwezip` to pack a `.kas` archive.

When `tuwe-issue` supplies the exact message, sign it with `sign` and return the address and the signature. When it supplies a 64-hex content hash and the user agrees to the spend, run `anchor`, then use `tx` to return whether the transaction is confirmed.
