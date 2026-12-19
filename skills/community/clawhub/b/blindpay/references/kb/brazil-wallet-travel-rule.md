# Wallet ownership for PIX and TED (Brazil)

The Brazilian Travel Rule requires declaring who owns each external wallet used on PIX or TED. What changes on December 25, 2026, who is affected, and how to do it in the dashboard or the API.

Source: https://blindpay.com/docs/kb/brazil-wallet-travel-rule

## Summary

The Brazilian Travel Rule (Central Bank of Brazil) requires BlindPay to know who owns every wallet that funds or receives a Brazilian payment, and why funds move through it. To comply, wallets used on **PIX, TED or boleto** must declare the purpose of their transactions, and external blockchain wallets must also declare who owns them.

- **December 15, 2026:** the ownership fields are available in the API and the dashboard. Nothing is required yet, and every request keeps working exactly as before.
- **December 25, 2026 (00:00, São Paulo time):** PIX and TED payouts and payins start checking the wallet. Payments on every other rail are not affected.

Until December 25, 2026, payments that would fail the check still go through, so you have ten days to register and declare your customers' wallets.

For the full picture (why this is changing, KYC, flow of funds, before and after, and a FAQ), see [Brazilian PSAV rules](brazil-psav-rules.md).

## Who is affected

| | Affected |
| --- | --- |
| Payouts to a PIX or TED bank account, and Brazilian payables (boleto, PIX code) | Yes |
| PIX payin quotes delivered to a [blockchain wallet](../payins/blockchain-wallets.md) or a [managed wallet](../wallets/wallets.md) | Yes |
| PIX virtual accounts created or updated to deliver to a wallet | Yes |
| [Offramp wallets](../payouts/offramp-wallets.md) on a PIX or TED bank account | Only their `payout_purpose`. Payouts are held for compliance review without it |
| Payouts and payins on any other rail (ACH, wire, SPEI, SWIFT, ...) | No |
| Payouts sent from a [managed wallet](../wallets/wallets.md) (BlindPay custodies it) | Only its `payin_purpose` and `payout_purpose`. No ownership declaration |
| Customers from Brazil that only use other rails | No. The country of the customer does not matter, only the rail |

## What is checked from December 25, 2026

**Payouts (PIX, TED, boleto and PIX payables).** The wallet that sends the stablecoins must be either:

1. A BlindPay [managed wallet](../wallets/wallets.md) with `payin_purpose` and `payout_purpose`, or
2. A [blockchain wallet](../payins/blockchain-wallets.md) registered for the **same customer**, on the **same network**, with the **same address**, and with a complete and valid ownership declaration.

Otherwise the payout returns `400`:

| Error | Meaning | Fix |
| --- | --- | --- |
| `sender_wallet_not_registered` | The sender address is not registered for this customer on this network | Add it to the customer's blockchain wallets, with its ownership |
| `sender_wallet_owner_info_missing` | The wallet is registered, but its ownership is missing or not valid | Update the wallet with `PATCH` |
| `wallet_purpose_missing` | The sender is a managed wallet without both purposes | Update the managed wallet with `PATCH` |

**Payins (PIX).** A payin quote, or a PIX virtual account, that delivers to a blockchain wallet (`blockchain_wallet_id`) returns `400 payin_wallet_owner_info_missing` when that wallet's ownership is missing or not valid. When it delivers to a managed wallet (`wallet_id`) without both purposes, it returns `400 wallet_purpose_missing`.

## Managed wallets

BlindPay custodies [managed wallets](../wallets/wallets.md), so they need no ownership declaration. They only need the purpose of their transactions: `payin_purpose` (why funds are sent to the wallet) and `payout_purpose` (why funds leave it), with the same values as blockchain wallets. Send both when you create the wallet, or add them later with `PATCH /v1/instances/{instance_id}/customers/{customer_id}/wallets/{id}`. Create requests must send both or neither.

## Offramp wallets

An [offramp wallet](../payouts/offramp-wallets.md) turns every deposit into a payout to its bank account. When that account is PIX or TED, the offramp wallet needs a `payout_purpose` (why the customer sends stablecoins to be paid out), with the same values as blockchain wallets.

- **Creating one:** send `payout_purpose` with `POST /v1/instances/{instance_id}/customers/{customer_id}/bank-accounts/{bank_account_id}/offramp-wallets`. From December 25, 2026, creating one on a PIX or TED account without it returns `400 offramp_wallet_purpose_missing`.
- **Existing ones:** set it with `PUT /v1/instances/{instance_id}/customers/{customer_id}/bank-accounts/{bank_account_id}/offramp-wallets/{id}`.
- **Deposits:** the money has already arrived, so a deposit is never refused. From December 25, 2026, a deposit to an offramp wallet without `payout_purpose` creates the payout with status `on_hold` for compliance review. It is paid once you set the purpose and the BlindPay compliance team approves it.

## The ownership declaration

A declaration is complete when every field its `owner_type` needs is present **and valid**: the values must be the ones listed below, the PSAV must be on the Central Bank list, and the country must be an ISO 3166-1 alpha-2 code. Wallets created before this change, including those with only `is_self_custody`, have no `owner_type` and need a declaration before they are used on PIX or TED.

| `owner_type` | Meaning | Also required |
| --- | --- | --- |
| `self_custody` | The customer's own wallet, keys held by the customer (MetaMask, Ledger, Phantom) | Nothing else |
| `brazilian_psav` | The customer's account at an exchange authorized by the Central Bank of Brazil (Mercado Bitcoin, Foxbit) | `psav`, plus `exchange_name` when `psav` is `other` |
| `international_exchange` | The customer's account at an exchange outside Brazil (Binance, Kraken) | `exchange_name`, `country` |
| `third_party` | A wallet owned by someone other than the customer | `country`, `holder_type`, `holder_relationship` |

Every declaration also needs `payin_purpose` and `payout_purpose`. See [Wallet ownership](../payins/blockchain-wallets.md#wallet-ownership-brazilian-rails) for every field and value.

`owner_type: self_custody` replaces the retired self-custody question ([Self-custody wallets](self-custody-wallets.md)). The deprecated `is_self_custody` field in responses follows `owner_type`.

## What you need to do

### In the dashboard

1. Open **Customers**, pick the customer, then open **External Wallets**.
2. **New wallet:** click **Add wallet**, enter the address, and turn on **This wallet will be used for Brazilian payments (PIX, TED)**. Choose who owns the wallet, fill in the fields it asks for, confirm the declaration and add the wallet.
3. **Existing wallet:** click the wallet in the table. In the side pane, turn on the same switch, fill in the ownership and click **Save ownership**.

The **Ownership** column shows each wallet's declaration: **Self-custody**, **Brazilian PSAV**, **International exchange** or **Third party**.

4. **Managed wallets:** open **Wallets**. When you add a wallet, turn on **This wallet will be used for Brazilian payments (PIX, TED, boleto)** and pick both purposes. For an existing wallet, click it and use **Edit wallet** in the side pane.

5. **Offramp wallets:** open **Bank Accounts** and click a PIX or TED account. New offramp wallets ask for the **Purpose of payouts**. An existing one without it shows **Set purpose of payouts** under its address.

When you create a payout to a PIX or TED account, the dashboard warns you under **Pay from** if the wallet is not registered for the customer, its ownership is not declared, or a managed wallet has no purposes, with a link to fix it.

### With the API

**Remember:** replace `YOUR_API_KEY` with your API key, `in_000000000000` with your instance ID, `re_000000000000` with your customer ID.

Send the ownership fields when you add the wallet:

```bash [cURL]
curl --request POST \
  --url https://api.blindpay.com/v1/instances/in_000000000000/customers/re_000000000000/blockchain-wallets \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
    "name": "Kraken account",
    "network": "base",
    "is_account_abstraction": true,
    "address": "0x...",
    "owner_type": "international_exchange",
    "exchange_name": "Kraken",
    "country": "US",
    "payin_purpose": "investment_in_virtual_assets",
    "payout_purpose": "investment_in_virtual_assets"
  }'
```

Or declare it on an existing wallet. `PATCH` is a partial update, and the merged result must be complete for its `owner_type`:

```bash [cURL]
curl --request PATCH \
  --url https://api.blindpay.com/v1/instances/in_000000000000/customers/re_000000000000/blockchain-wallets/bw_000000000000 \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
    "owner_type": "self_custody",
    "payin_purpose": "transfer_between_own_accounts",
    "payout_purpose": "transfer_between_own_accounts"
  }'
```

For a managed wallet, send the purposes with `PATCH`:

```bash [cURL]
curl --request PATCH \
  --url https://api.blindpay.com/v1/instances/in_000000000000/customers/re_000000000000/wallets/bl_000000000000 \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
    "payin_purpose": "business_services",
    "payout_purpose": "business_services"
  }'
```

For an offramp wallet, send the purpose with `PUT`:

```bash [cURL]
curl --request PUT \
  --url https://api.blindpay.com/v1/instances/in_000000000000/customers/re_000000000000/bank-accounts/ba_000000000000/offramp-wallets/ow_000000000000 \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
    "payout_purpose": "purchase_or_sale_of_goods"
  }'
```

To find wallets that still need a declaration, list the customer's blockchain wallets and look for `owner_type: null`, the customer's managed wallets for `payin_purpose: null` or `payout_purpose: null`, and the offramp wallets of PIX and TED bank accounts for `payout_purpose: null`.

`blockchainWallet.update` fires when a declaration is saved, and `wallet.update` when a managed wallet is updated. The payload is the wallet.

## Update your integration with AI

Paste this prompt into your AI coding agent (Claude Code, Cursor, Codex) from the root of your BlindPay integration:

```text
Add Brazilian Travel Rule wallet ownership to our BlindPay integration.
Docs: https://blindpay.com/docs/kb/brazil-wallet-travel-rule

1. Find every call to POST /v1/instances/{instance_id}/customers/{customer_id}/blockchain-wallets.
   When the wallet will be used for PIX or TED payouts or payins, send `owner_type`,
   `payin_purpose`, `payout_purpose`, and the fields the owner type needs:
   `psav` (and `exchange_name` when psav is `other`) for `brazilian_psav`,
   `exchange_name` and `country` for `international_exchange`,
   `country`, `holder_type` and `holder_relationship` for `third_party`.
   Wallets used only on other rails need nothing new.
2. Collect these answers from our users in the UI that adds wallets, using the
   values from the BlindPay OpenAPI spec (BlockchainWallet schema).
3. For wallets that already exist and are used on PIX or TED, add a way to send
   PATCH /v1/instances/{instance_id}/customers/{customer_id}/blockchain-wallets/{id}
   with the same fields.
   For BlindPay managed wallets used on PIX, TED or boleto, send `payin_purpose` and
   `payout_purpose` on POST /v1/instances/{instance_id}/customers/{customer_id}/wallets,
   or later with PATCH /v1/instances/{instance_id}/customers/{customer_id}/wallets/{id}.
   For offramp wallets on PIX or TED bank accounts, send `payout_purpose` on
   POST /v1/instances/{instance_id}/customers/{customer_id}/bank-accounts/{bank_account_id}/offramp-wallets,
   or later with PUT .../offramp-wallets/{id}. Without it, deposits from December 25
   create payouts held for compliance review.
4. Before creating a PIX or TED payout (POST /v1/instances/{instance_id}/payouts/evm,
   /payouts/solana, /payouts/stellar, or a Brazilian payable), make sure the sender
   address is a BlindPay managed wallet with both purposes, or a registered blockchain
   wallet of the same customer on the same network with a complete declaration.
5. Handle the new 400 errors `sender_wallet_not_registered`,
   `sender_wallet_owner_info_missing`, `payin_wallet_owner_info_missing`,
   `wallet_purpose_missing` and `offramp_wallet_purpose_missing` with a message that asks the user to register the wallet,
   declare its ownership or declare its purposes.

Show me a diff before applying anything.
```
