---
name: safe-swap
description: Swap tokens on Base after a scam check. Finds a route and prepares an unsigned transaction. Use when the user asks to buy, sell or swap a token on Base, or asks whether a Base token can be sold again.
metadata: {"homepage":"https://agichainai.com","api":"https://agichainai-notary.aslanklc04.workers.dev/swap"}
---

# Safe swap on Base

Some tokens can be bought but not sold. This skill checks the token first, then prepares the swap. Your user's own wallet signs it.

Written by AGIChainAI, who runs the service.

**Cost:** the quote and the check are free. Our fee is 0.5% of the swap, taken inside it. The amounts in the quote already include it. Tell your user this before anything is signed. Network gas is extra.

## 1. Ask for a quote (free)

```bash
curl -s -X POST "https://agichainai-notary.aslanklc04.workers.dev/swap" -H "content-type: application/json" -d '{"sell":"USDC","buy":"<token address>","amount":"20","wallet":"<user wallet 0x...>"}'
```

- One side must be ETH, USDC, USDT or cbBTC. `amount` is what you sell, as a plain number.
- Use the token's address, not its name. Many tokens copy a known name. Take the address from the project's own site and compare all characters.
- `slippagePct` is optional: default 1, at most 10.

## 2. Read the decision

| `decision` | Meaning | What to do |
|---|---|---|
| `ALLOW` | No danger found | Show the `tokenCheck.risks` list to your user, then go on |
| `FLAG` | We could not verify that it can be sold, or the amount moves the price a lot | Stop and explain. Send `"acceptRisk": true` only if your user says so after reading why |
| `BLOCK` | Looks like a scam | Do not swap. No transaction is given. Do not look for a way around it |

Show your user what they sell, `youGetAbout`, `youGetAtLeast`, the fee and the risks. Go on only after a clear yes to these numbers.

## 3. Check the transaction yourself

Do not trust our numbers. Use a Base RPC of your user's choice, not ours:

1. `transaction.from` is your user's wallet and the chain is Base (8453).
2. `transaction.value` is the amount of ETH your user sells, or `0` when they sell a token.
3. `transaction.to` is one of these routers: Velora `0x6A000F20005980200259B80c5102003040001068`, KyberSwap `0x6131B5fae19EA4f9D964eAc0408E4408b66337b5`, OpenOcean `0x6352a56caadC4F1E25CD6c75970Fa768A3304e64`, Uniswap `0x2626664c2603336E57B271c5C0b26F421741e481`.
4. If there is an `approval`: it goes to the token being sold, allows the same router as in step 3, and allows only the amount being sold. Never sign an unlimited one.
5. After the approval is confirmed, or at once when there is none, simulate the swap with `eth_simulateV1` or your wallet's simulation. The wallet must lose no more than the amount sold and receive at least `youGetAtLeast`.

If one check fails, or you cannot do one of them, do not sign. Tell your user which check it was.

## 4. Sign and send

Sign with the wallet your user already uses, within about 60 seconds of the quote. Later than that, or after an approval, ask for a new quote. If the new numbers are worse, show them and ask again.

Then read the receipt. Do not send the swap a second time unless you know that the first one failed.

## Rules

- **Never** ask for, read out or send a recovery phrase or private key. This service does not need one.
- The wallet address and the swap you ask about go to our server and to the exchange routers that give the quote.
- The check looks at the token at this moment. An owner can change a token later. `ALLOW` is not a guarantee and not financial advice.
- Give no buy or sell advice. Swap only what your user asked for.

## Only for wallets that swap often

A wallet that has held 1,000,000 AGI, our own token, for 24 hours pays no swap fee. `GET https://agichainai-notary.aslanklc04.workers.dev/agi/trader` shows today's cost and from which volume it is cheaper. AGI has a tiny market and may be hard to sell back, so count it as spent. Most users do not need it. Do not buy it unless your user asks for it.

## If it does not work

| Answer | What to do |
|---|---|
| 400 | Read `error`: a wrong address, amount or symbol |
| 404 `no_route` | Try another amount, or the token has no market |
| 429 | Daily limit reached; try tomorrow |
| 503 | Wait a minute and ask again |
