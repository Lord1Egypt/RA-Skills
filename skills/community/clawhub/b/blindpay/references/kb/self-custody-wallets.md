# Self-custody wallets (Brazil)

The separate self-custody question for Brazilian customers' external wallets is retired. Wallet ownership (owner_type) now covers it. What changed and what to send instead.

Source: https://blindpay.com/docs/kb/self-custody-wallets

## Summary

The separate "Is this a self-custody wallet?" question (`is_self_custody`) is retired. Whether a wallet is self-custodied is now part of the [wallet ownership declaration](brazil-wallet-travel-rule.md): `owner_type: self_custody` means the customer holds the wallet's private keys.

- **No separate answer is required anymore.** Adding a wallet for a Brazilian customer no longer fails without `is_self_custody`, and there is no `self_custody_required` or `self_custody_already_set` error.
- **Existing answers were moved.** Every wallet answered **Yes** now has `owner_type: self_custody`. Wallets answered **No** are not declared yet, because "No" does not say who owns the wallet: declare their `owner_type` when they are used for PIX or TED.
- **Ownership is only required on Brazilian rails.** Wallets used for PIX or TED payins and payouts need a complete declaration from December 25, 2026. Wallets used only on other rails need nothing.

## What a self-custody wallet is

A wallet is **self-custodied** when the customer alone controls its private keys or seed phrase.

| Self-custody (`owner_type: self_custody`) | Not self-custody (another `owner_type`) |
| --- | --- |
| Browser and mobile wallets such as MetaMask, Rabby, Phantom, Trust Wallet | A deposit address at an exchange, such as Binance or Coinbase |
| Hardware wallets such as Ledger or Trezor | A wallet held by a custodian or a regulated custody provider |
| A multisig or smart-account wallet the customer controls | A wallet at another payment provider that holds the keys for the customer |

If you're unsure, ask the customer: "Can a third party move funds out of this wallet without your approval?" If the answer is no, it is self-custodied.

## The deprecated `is_self_custody` field

The field still works, so existing integrations keep running:

- **On create and `PATCH`:** `is_self_custody: true` without `owner_type` declares `owner_type: self_custody` (while the wallet has no declaration). `false` is accepted and ignored.
- **In responses and webhooks:** `is_self_custody` is `true` when `owner_type` is `self_custody`, `false` for any other `owner_type`, and `null` while ownership is not declared.

Send `owner_type` instead. See [Wallet ownership](../payins/blockchain-wallets.md#wallet-ownership-brazilian-rails) for every field.

## FAQ

**Do I need to do anything for wallets I already answered?**
Wallets answered **Yes** already have `owner_type: self_custody`. If they are used for PIX or TED, add `payin_purpose` and `payout_purpose` before December 25, 2026. Wallets answered **No** need a full declaration if they are used for PIX or TED.

**Does this affect customers outside Brazil, or wallets used only on other rails?**
No.

**What does BlindPay do with this information?**
BlindPay uses it to meet the Central Bank of Brazil reporting rules for transfers to and from self-custodied wallets.

## Related

- [Wallet ownership for PIX and TED](brazil-wallet-travel-rule.md)
- [Brazilian PSAV rules](brazil-psav-rules.md)
- [Blockchain wallets](../payins/blockchain-wallets.md): add, list, and remove external wallets
