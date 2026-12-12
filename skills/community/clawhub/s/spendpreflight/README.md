# Check before you pay

A seatbelt for your AI shopper: it checks the store before it pays.

Built for shopping: checks the store, the payee and the price against your limit — not just whether an API works.

Ask your shopping assistant to check an order, a wallet address or a website asking for payment. You get **pass**, **caution** or **stop**, plus a short reason. The skill never moves money.

## Before the check goes to SpendPreflight

The first step shows a private preview. Your assistant must ask before it sends anything to SpendPreflight at https://api.spendpreflight.com. You can say no. You’ll get a caution and the check stops.

- For a store, we receive the store web address, item, price, spending limit and currencies. Those details can reveal what you want to buy and how much you can spend.
- For a payee, we receive the public wallet address. Sharing it can connect you to that wallet.
- For a payment page, we receive its web address and visit it without paying. Anyone with the report link can read it for seven days.

Keep names, private links and account details out of the check. Permission covers one check. You still decide whether to pay.

## Install

With OpenClaw and Node.js 20 or newer, run this after the new release is published.

    openclaw skills install spendpreflight

## Example

“Check this $32 notebook at https://example.com/shop before I pay. My limit is $25.”

After you approve sharing those details, the result is **stop** — The price is above your order limit.

## What the check mark means

**Verified store ✓** links to the store’s dated review. **not yet verified** means we don’t have a completed profile to show. It says nothing about the shop’s trustworthiness. Neither label changes the payment decision.

Each completed store check adds to a monthly total for that website. The store sees only its count, with no shopper details or wallet addresses.

## Price and privacy

**$0 per check.** No account, wallet or key is needed for these checks. Separate paid services on Base cost 0.01 USDC for a payee check or a deep store check and 0.02 USDC for a full payment review. This skill never starts them.

SpendPreflight receives the public details you choose to check. A store check compares the order with your rules. A wallet check looks for an exact address on the U.S. sanctions list. An x402 check reads a public payment request without paying. Anyone with its report link can see that report for seven days.

A pass cannot prove who owns a wallet, that a shop will deliver, or that a payment is safe. Review the actual amount and recipient before paying.

[SpendPreflight](https://spendpreflight.com)
