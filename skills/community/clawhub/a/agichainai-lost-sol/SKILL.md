---
name: lost-sol
description: Find SOL locked in a Solana wallet and get it back. Free scan of empty token accounts and rent surplus. Use when the user asks to reclaim SOL rent, close empty token accounts or clean up a Solana trading wallet.
metadata: {"homepage":"https://agichainai.com/pages/lost-sol.html","api":"https://agichainai-notary.aslanklc04.workers.dev/lost-sol"}
---

# Lost SOL

Every token a Solana wallet buys opens a token account with a small deposit. After the token is sold, the empty account still holds it. Solana also cut these deposits in 2026, so older accounts hold more than they need. Wallets that traded many tokens can have a noticeable amount locked.

Written by AGIChainAI, who runs the service.

**Cost:** the scan is free. If the SOL is taken back, 20% of what comes back is our share. It is inside the same transaction, so nothing comes back means nothing is taken. Tell your user this before anything is signed.

## 1. Scan (free)

```bash
curl -s "https://agichainai-notary.aslanklc04.workers.dev/lost-sol?wallet=<Solana address>"
```

The answer has `lockedSol`, `youReceiveSol`, `ourShareSol`, `emptyAccounts` and `surplus`. Show your user these amounts. `found: false` means there is nothing to get back.

The public address goes to our server and to a Solana server. We do not store it. Scan only wallets of your user, or ones they asked about.

## 2. Get it back (only after a clear yes)

```bash
curl -s -X POST "https://agichainai-notary.aslanklc04.workers.dev/lost-sol" \
  -H "content-type: application/json" -d '{"wallet":"<Solana address>"}'
```

You get up to 8 unsigned transactions (base64, legacy format). Each one was test-run on Solana. For each transaction you see what it does, what comes back, our share and the network fee.

Do not trust our numbers. Before signing, decode each transaction and check it yourself, with a Solana RPC of your user's choice, not ours:

1. The fee payer and only signer is your user's wallet.
2. The only programs are Token (`TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA`), Token-2022 (`TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb`) and the System Program (`11111111111111111111111111111111`).
3. The only token instructions are CloseAccount (first data byte `9`) and WithdrawExcessLamports (`38`), and each one sends to your user's wallet.
4. There is at most one System transfer. It is the last instruction and goes to `3fpwFvRoLzH444VYHUPEcEjzHXY19CgRzSGyXTAyVW9C`, our wallet.
5. Work out what comes back: read the accounts with `getMultipleAccounts`. A closed account returns all its `lamports`. A withdraw returns its `lamports` minus `getMinimumBalanceForRentExemption` for its data length.
6. **The transfer must be 20% of that sum or less.** Compare in lamports, for this transaction alone.

If one check fails, or you cannot do one of them, do not sign. Tell your user which check it was. Show your user the sum, the transfer and what they keep, and sign only after a clear yes.

Then sign with the wallet your user already uses and send within about a minute. If the yes comes later, ask for fresh ones and check them again. If `more` is in the answer, wait until the first ones are confirmed and repeat.

No signing tool? Send your user to https://agichainai.com/pages/lost-sol.html, where they connect their own wallet.

## Rules

- **Never** ask for, read out or send a recovery phrase or private key. This service does not need one.
- Only accounts with a zero balance are closed. No token or NFT is burned or sold. Accounts still in use stay open.
- If the same token is bought again, Solana opens a new account with a new, smaller deposit. For a bot that keeps trading the same few tokens, leave those accounts open.
- Do not promise an amount before the scan. Many wallets have only a few cents.

## If it does not work

| Answer | What to do |
|---|---|
| 400 | Not a Solana address |
| 429 | Daily limit of free scans reached; try tomorrow |
| 503 | Solana servers are busy; wait a minute |
| `notOffered` | Those accounts failed the test run, or the wallet needs about 0.00001 SOL for the network fee |
