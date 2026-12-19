# Offramp wallets

What a BlindPay offramp wallet is, the chains and stablecoins it supports, minimums, and how deposits automatically convert to a fiat payout.

Source: https://blindpay.com/docs/offramp-wallets

An offramp wallet is a blockchain wallet that BlindPay creates and manages for you, tied to one of your customer's bank accounts. Every USDC or USDT deposit it receives is automatically converted to fiat and paid out to that bank account, with no quote or execute call on your side. It is the stablecoin-side mirror of a [virtual account](../virtual-accounts/virtual-accounts.md): where a virtual account turns incoming fiat into stablecoin, an offramp wallet turns incoming stablecoin into fiat.

## How it works

BlindPay always creates a [payout](payouts.md) automatically whenever the wallet receives a USDC or USDT transaction. You share the wallet's deposit address with whoever is paying your customer; the moment funds land, conversion and settlement to the linked bank account happen on their own.

### Supported chains and stablecoins

| Chain | Stablecoins | Minimum |
| --- | --- | --- |
| Tron | USDT only | 200 USDT |
| Solana | USDC only | 50 USDC |
| Ethereum | USDC only | No fixed minimum* |
| Polygon | USDC and USDT | No fixed minimum* |
| Arbitrum | USDC only | No fixed minimum* |
| Base | USDC only | No fixed minimum* |
| Tempo | USDC only | No fixed minimum* |
| Arc | USDC only | No fixed minimum* |

*The deposit only needs to cover its fees. A deposit smaller than the total fees is not converted: no payout or quote is created, and the funds stay at the wallet's deposit address rather than being refunded automatically. Nothing fails an API call here since no API call triggered the deposit, and you won't get a payout webhook for it, so treat deposits below the minimum as something to monitor for and recover manually, not something the API surfaces an error for.

Each mainnet network above has a matching testnet for development instances: `solana_devnet`, `sepolia`, `polygon_amoy`, `arbitrum_sepolia`, `base_sepolia`, `tempo_testnet`, `arc_testnet`. Development instances receive USDB, BlindPay's test stablecoin, instead of USDC/USDT.

A production instance can only create offramp wallets on mainnet networks; a development instance can only create them on the matching testnet. Requesting the wrong kind fails with `BLOCKCHAIN_NETWORK_NOT_SUPPORTED`.

**Warning:**

If the destination bank account is `type: "sepa"`, only a subset of these networks is available as a deposit network, see [SEPA bank accounts](#sepa-bank-accounts) below.

## Create an offramp wallet

An offramp wallet is created on an existing bank account, which becomes its payout destination. Once created, it has a deposit address on the network you chose; anything sent to that address is converted and paid out automatically.

**Note:**

Offramp wallets on PIX and TED bank accounts need a `payout_purpose` from December 25, 2026. See [Wallet ownership for PIX and TED](../kb/brazil-wallet-travel-rule.md#offramp-wallets).

### Prerequisites

**Before you start:**

1. Create an account at https://app.blindpay.com/sign-up
2. Create a development instance (see essentials/instances.md)
3. Create your API key (see essentials/api-keys.md)

You must also [create a customer](../essentials/customers.md) and add a [bank account](bank-accounts.md) before creating an offramp wallet. The customer must be approved and the bank account must have `status: "approved"`, otherwise the request fails with `customer_not_approved` or `bank_account_not_approved`. The wallet inherits that bank account as its payout destination. The bank account can't belong to a [payable](../payables/payables.md): one created for a payable is locked to it, and creating an offramp wallet on it fails with `bank_account_owned_by_payable`.

A bank account can only have one offramp wallet per network. Creating a second one for the same bank account and network fails with `offramp_wallet_already_exists`; save the `id` and `address` from the first response, or use a different network.

### The request

**Remember:** replace `YOUR_API_KEY` with your API key, `in_000000000000` with your instance ID, `re_000000000000` with your customer ID.

```bash [cURL]
curl --request POST \
  --url https://api.blindpay.com/v1/instances/in_000000000000/customers/re_000000000000/bank-accounts/ba_000000000000/offramp-wallets \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
  "network": "tron"
}'
```

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `network` | enum | Yes | Production: `tron`, `solana`, `ethereum`, `polygon`, `arbitrum`, `base`, `tempo`, `arc`. Development instances use the matching testnets: `solana_devnet`, `sepolia`, `polygon_amoy`, `arbitrum_sepolia`, `base_sepolia`, `tempo_testnet`, `arc_testnet`. |
| `external_id` | string | No | Your own reference for the wallet, echoed back on the response. |
| `partner_fee_id` | string | No | A [partner fee](#partner-fee) (`pf_...`) of your instance, charged on every payout this wallet creates. |
| `refund_wallet_address` | string | No | Where refunds of this wallet's payouts go. See [Refund wallet address](#refund-wallet-address). |

The response includes `id` (`ow_...`), `network`, `address`, `circle_wallet_id` (null for Tempo-network wallets, which use a different custody provider), and your `external_id`. Share `address` with whoever is paying your customer: any USDC or USDT sent to it on the chosen network is converted and paid out to the linked bank account automatically.

If your instance has email notifications enabled, BlindPay emails the customer as soon as the deposit triggers a payout, with the subject `Payout Initiated - <Network> Deposit Received`.

### Partner fee

Deposits create payouts automatically, so there is no quote request where you could pass a `partner_fee_id`. Instead, pin a [partner fee](../essentials/partner-fees.md) to the wallet: pass `partner_fee_id` on creation, or set it later on an existing wallet.

```bash [cURL]
curl --request PUT \
  --url https://api.blindpay.com/v1/instances/in_000000000000/customers/re_000000000000/bank-accounts/ba_000000000000/offramp-wallets/ow_000000000000 \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
  "partner_fee_id": "pf_000000000000"
}'
```

Send `"partner_fee_id": null` to remove the fee, or omit the field to leave it unchanged. The fee must belong to the same instance and not be deleted, otherwise the request fails with `partner_fee_not_found`.

Every payout created from a deposit to the wallet then charges the fee set in the configuration's `payout_method_fees` for the wallet's bank account type, reported as `partner_fee` on the payout webhooks. The partner fee counts toward the fees a deposit must cover, so it raises the minimum deposit on networks without a fixed minimum. Wallets without a pinned fee charge no partner fee; there is no instance-wide default for offramp wallets. Deleting a fee configuration removes it from every wallet it is pinned to.

### Refund wallet address

When a payout created from a deposit fails or is refunded, BlindPay sends the stablecoins back to the wallet that sent the deposit. If deposits come from an exchange or any other shared (omnibus) wallet, that address may not credit your customer, so set a `refund_wallet_address` on the wallet: pass it on creation, or set it later on an existing wallet.

```bash [cURL]
curl --request PUT \
  --url https://api.blindpay.com/v1/instances/in_000000000000/customers/re_000000000000/bank-accounts/ba_000000000000/offramp-wallets/ow_000000000000 \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
  "refund_wallet_address": "0xDD6a3aD0949396e57C7738ba8FC1A46A5a1C372C"
}'
```

The address must be valid on the wallet's network (a Tron address for a `tron` wallet, a Solana address for a `solana` wallet, a `0x` address for EVM networks), otherwise the request fails with `invalid_refund_wallet_address`. Send `"refund_wallet_address": null` to go back to refunding the sending wallet, or omit the field to leave it unchanged.

The address is read when a deposit arrives and stored on that payout's quote, so changing it later does not redirect refunds of payouts already in progress. You can also set it from the dashboard, in the actions menu of each offramp wallet on the bank account.

### SEPA bank accounts

An offramp wallet on a `sepa` bank account only supports a subset of deposit networks, since each network needs individual Travel Rule approval. Supported: `ethereum`, `base`, `arbitrum`, `polygon` (and their development testnets), and `solana`/`solana_devnet`. `tron`, `tempo`/`tempo_testnet` and `arc`/`arc_testnet` are not supported for SEPA. Requesting an unsupported network fails with `sepa_offramp_wallet_network_not_supported`.

### Faster Payments bank accounts

An offramp wallet on a `faster_payments` bank account supports the same deposit networks as SEPA: `ethereum`, `base`, `arbitrum`, `polygon` (and their development testnets), and `solana`/`solana_devnet`. `tron`, `tempo`/`tempo_testnet` and `arc`/`arc_testnet` are not supported for Faster Payments. Requesting an unsupported network fails with `faster_payments_offramp_wallet_network_not_supported`.

## Retrieve an offramp wallet

**Remember:** replace `YOUR_API_KEY` with your API key, `in_000000000000` with your instance ID, `re_000000000000` with your customer ID.

```bash [cURL]
curl --url https://api.blindpay.com/v1/instances/in_000000000000/customers/re_000000000000/bank-accounts/ba_000000000000/offramp-wallets/ow_000000000000 \
  --header 'Authorization: Bearer YOUR_API_KEY'
```

| Field | Type | Notes |
| --- | --- | --- |
| `id` | string | `ow_...` |
| `external_id` | string or null | Your own reference, if you set one. |
| `instance_id`, `customer_id`, `bank_account_id` | string | The parents this wallet belongs to. |
| `circle_wallet_id` | string or null | Set for Circle-backed networks, null for `tempo`/`tempo_testnet`. |
| `network` | enum | See supported networks above. |
| `address` | string | The deposit address. |
| `partner_fee_id` | string or null | The [partner fee](#partner-fee) charged on this wallet's payouts, if any. |
| `refund_wallet_address` | string or null | Where refunds of this wallet's payouts go. Null means back to the wallet that sent the deposit. |
| `created_at`, `updated_at` | date-time | |

To list every offramp wallet on a bank account, call `GET /v1/instances/{instance_id}/customers/{customer_id}/bank-accounts/{bank_account_id}/offramp-wallets`. It returns an array, or 404 `offramp_wallets_not_found` when the bank account has none.

## Related

- [Payouts](payouts.md): the payout created automatically on each deposit
- [Bank accounts](bank-accounts.md): the settlement destination
- [Payables](../payables/payables.md): a bank account owned by a payable can't be used for an offramp wallet
- [Partner fees](../essentials/partner-fees.md#offramp-wallets): earn a fee on every offramp wallet payout
- [Virtual accounts](../virtual-accounts/virtual-accounts.md): the fiat-side mirror
