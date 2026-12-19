# Blockchain wallets

Register an external, customer-controlled wallet address to receive stablecoin payins and send stablecoin payouts.

Source: https://blindpay.com/docs/blockchain-wallets

A blockchain wallet (`bw_...`) is an externally owned wallet that your customer controls, not BlindPay. You register its address so BlindPay can deliver stablecoins to it or read a balance from it, but BlindPay never holds the private keys and cannot move funds out of it without the customer's signature or on-chain authorization.

For a BlindPay-custodied alternative where you do not need the customer to sign anything, see [Managed wallet](../wallets/wallets.md).

**Note:**

Non-custodial by design: BlindPay cannot access, freeze, or recover funds in a blockchain wallet. If a payin or payout is misdirected because of a wrong address, BlindPay cannot reverse the on-chain transfer.

## What it's used for

A blockchain wallet is the endpoint on both sides of a stablecoin movement:

- **Payin delivery target.** On a [payin quote](payin-quotes.md), set `blockchain_wallet_id` to a `bw_...` ID and the stablecoin lands in that wallet once the payin completes.
- **Payout source.** On a [payout](../payouts/payouts.md), the customer authorizes the transfer out of their own blockchain wallet: an on-chain [`approve` on EVM](../payouts/payout-evm.md), a [signed Stellar transaction](../payouts/payout-stellar.md), or a [Solana delegation](../payouts/payout-solana.md), depending on the network.

## Supported networks

| Network | Type | Notes |
| --- | --- | --- |
| `ethereum` | EVM, production | |
| `polygon` | EVM, production | |
| `base` | EVM, production | |
| `arbitrum` | EVM, production | |
| `stellar` | Non-EVM, production | |
| `solana` | Non-EVM, production | |
| `tron` | Non-EVM, production | Beta, requires the `otc` subscription feature on the instance |
| `tempo` | EVM, production | |
| `arc` | EVM, production | |
| `sepolia` | EVM, development | Ethereum testnet |
| `polygon_amoy` | EVM, development | Polygon testnet |
| `base_sepolia` | EVM, development | Base testnet |
| `arbitrum_sepolia` | EVM, development | Arbitrum testnet |
| `stellar_testnet` | Non-EVM, development | |
| `solana_devnet` | Non-EVM, development | |
| `tempo_testnet` | EVM, development | Tempo testnet |
| `arc_testnet` | EVM, development | Arc testnet |

Development instances only accept the testnet networks; production instances only accept the mainnet networks. See [Supported chains](../kb/supported-chains.md) for the full chain and token matrix.

## Prerequisites

**Before you start:**

1. Create an account at https://app.blindpay.com/sign-up
2. Create a development instance (see essentials/instances.md)
3. Create your API key (see essentials/api-keys.md)

A customer must exist before you add a blockchain wallet for them.

**Note:**

Every POST, PATCH and DELETE call on this page accepts an optional `Idempotency-Key` header. Retrying with the same key and an identical body replays the original response instead of registering or removing the wallet twice; reusing a key with a different body returns an error. Keys are kept for 24 hours.

## Add a blockchain wallet

There are two ways to register a wallet address, controlled by the `is_account_abstraction` field:

- **Signed message (`is_account_abstraction: false`)**, EVM networks only. The customer signs a message with their wallet, and BlindPay recovers the address from the signature server-side, so you never send an address BlindPay has to trust blindly.
- **Direct address (`is_account_abstraction: true`)**, any supported network. You submit the address directly. Despite the field name, this is also how you register Stellar, Solana, and Tron addresses, and how you register EVM smart-contract wallets that cannot produce the standard signature flow.

**Warning:**

Double-check the address before submitting it, especially with the direct-address method. BlindPay cannot verify that an address you paste in actually belongs to your customer, and a stablecoin delivered to the wrong address cannot be recovered.

### Signed message flow

The steps are:

### Get the message to sign

**Remember:** replace `YOUR_API_KEY` with your API key, `in_000000000000` with your instance ID, `re_000000000000` with your customer ID.

```bash [cURL]
curl https://api.blindpay.com/v1/instances/in_000000000000/customers/re_000000000000/blockchain-wallets/sign-message \
  --header 'Authorization: Bearer YOUR_API_KEY'
```

This returns a fixed message string for the customer to sign. It does not change between requests.

### Sign the message

Use a library like wagmi or ethers.js to sign the message with the customer's wallet and get the signature transaction hash.

```js [ethers.js]
import { signMessage } from '@wagmi/core'

// setup your wagmiConfig
const message = '<returned_from_sign-message_endpoint>'

const signature_tx_hash = await signMessage(wagmiConfig, {
  message,
})
```

### Add the blockchain wallet

Submit the signature. BlindPay recovers the address and stores it, so `address` is omitted from the request body.

```bash [cURL]
curl --request POST \
  --url https://api.blindpay.com/v1/instances/in_000000000000/customers/re_000000000000/blockchain-wallets \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
    "name": "John personal wallet",
    "network": "polygon",
    "is_account_abstraction": false,
    "signature_tx_hash": "0x..."
  }'
```

### Direct address flow

Set `is_account_abstraction: true` and pass the `address` field directly. This is the only option for `stellar`, `solana`, and `tron`, and it also covers EVM smart-contract wallets.

```bash [cURL]
curl --request POST \
  --url https://api.blindpay.com/v1/instances/in_000000000000/customers/re_000000000000/blockchain-wallets \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
    "name": "John personal wallet",
    "network": "polygon",
    "is_account_abstraction": true,
    "address": "0x..."
  }'
```

Each network validates the address format server-side (for example Stellar addresses must start with `G`, Solana addresses are base58, Tron addresses start with `T`), but this is a format check, not proof of ownership. It cannot substitute for the signed-message flow's guarantee.

## Self-custody (Brazilian customers)

The separate self-custody question is retired: whether a wallet is self-custodied is now its [ownership declaration](#wallet-ownership-brazilian-rails), `owner_type: self_custody`. `is_self_custody` is deprecated: `true` without `owner_type` still declares `owner_type: self_custody`, `false` is ignored, and responses derive it from `owner_type`. Adding a wallet for a Brazilian customer no longer requires it. See [Self-custody wallets](../kb/self-custody-wallets.md).

## Wallet ownership (Brazilian rails)

The Brazilian Travel Rule (Central Bank of Brazil) requires BlindPay to know who owns every wallet that funds or receives a Brazilian payment. Declare it only on wallets used for PIX or TED payins and payouts: wallets used only on other rails (for example USD) do not need it, whatever the customer's country. The [wallet ownership guide](../kb/brazil-wallet-travel-rule.md) covers the timeline, the dashboard and the errors.

| Field | When | Values |
| --- | --- | --- |
| `owner_type` | Always | `self_custody`, `brazilian_psav`, `international_exchange`, `third_party` |
| `payin_purpose` | Always | Purpose of payins sent to this wallet, for example `business_services` |
| `payout_purpose` | Always | Purpose of payouts funded from this wallet |
| `psav` | `owner_type` is `brazilian_psav` | The 8-digit CNPJ root of the PSAV as listed by the Central Bank, or `other`. Get the list from [`GET /v1/available/brazilian-psavs`](https://api.blindpay.com/reference#tag/available) |
| `exchange_name` | `owner_type` is `international_exchange`, or `psav` is `other` | The exchange name |
| `country` | `owner_type` is `international_exchange` or `third_party` | ISO 3166-1 alpha-2 country where the exchange account is held, or where the third-party holder lives or is incorporated |
| `holder_type` | `owner_type` is `third_party` | `individual` or `business` |
| `holder_relationship` | `owner_type` is `third_party` | `same_economic_group` or `other` |

Purpose values: `purchase_or_sale_of_goods`, `import_of_goods`, `export_of_goods`, `business_services`, `computer_and_information_services`, `software_licensing`, `financial_services`, `business_consulting`, `advertising_and_marketing`, `commercial_commissions`, `other_technical_or_professional_services`, `other_services`, `international_travel`, `transfer_between_own_accounts`, `salary_or_payroll`, `family_maintenance`, `donation_or_transfer_without_consideration`, `reimbursement_within_same_economic_group`, `other_current_transfers`, `investment_in_virtual_assets`, `gaming_and_betting`, `other`.

Send the fields when creating a wallet (all of them that apply to the `owner_type`), or update an existing wallet with `PATCH`. `PATCH` is a partial update: send only the fields that change, and BlindPay merges them with the saved answer. The merged answer must still be complete for its `owner_type`, otherwise the request returns `400` listing the missing fields. Changing `owner_type` keeps the purposes but starts the other fields over, so send the ones the new `owner_type` needs; fields that do not apply are cleared, and `is_self_custody` always follows `owner_type` (`true` only for `self_custody`).

```bash [cURL]
curl --request PATCH \
  --url https://api.blindpay.com/v1/instances/in_000000000000/customers/re_000000000000/blockchain-wallets/bw_000000000000 \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
    "owner_type": "third_party",
    "payin_purpose": "business_services",
    "payout_purpose": "purchase_or_sale_of_goods",
    "country": "US",
    "holder_type": "business",
    "holder_relationship": "same_economic_group"
  }'
```

A declaration counts as complete only when every field its `owner_type` needs is present and valid (allowed values, a PSAV from the Central Bank list, an ISO country). Wallets without `owner_type`, including those with only `is_self_custody`, have no declaration.

From December 25, 2026 (São Paulo time), and only on PIX and TED:

- A payout to a PIX or TED bank account (or a Brazilian payable) must be sent from a BlindPay-managed wallet, or from a blockchain wallet registered for that customer on the same network with a complete declaration. Otherwise it returns `400` with `sender_wallet_not_registered` or `sender_wallet_owner_info_missing`.
- A PIX payin quote to a blockchain wallet without a complete declaration returns `400` with `payin_wallet_owner_info_missing`.

Until then these requests keep working as before. Payouts and payins on every other rail never check wallet ownership.

## Response fields

| Field | Description |
| --- | --- |
| `id` | `bw_...` |
| `name` | The label you supplied |
| `network` | One of the supported networks above |
| `is_account_abstraction` | Whether the wallet was registered by direct address (`true`) or signed message (`false`) |
| `address` | The wallet address, lower-cased for EVM networks |
| `signature_tx_hash` | The signature used to derive `address`, present only when the wallet was registered via the signed-message flow (`is_account_abstraction: false`) |
| `is_self_custody` | Deprecated. `true` when `owner_type` is `self_custody`, `false` for other owner types, `null` until ownership is declared; see [Self-custody](#self-custody-brazilian-customers) |
| `owner_type`, `payin_purpose`, `payout_purpose`, `psav`, `exchange_name`, `country`, `holder_type`, `holder_relationship` | Wallet ownership; see [Wallet ownership](#wallet-ownership-brazilian-rails). `null` until declared |

## List and retrieve wallets

**Remember:** replace `YOUR_API_KEY` with your API key, `in_000000000000` with your instance ID, `re_000000000000` with your customer ID.

List every wallet registered for a customer:

```bash [cURL]
curl https://api.blindpay.com/v1/instances/in_000000000000/customers/re_000000000000/blockchain-wallets \
  --header 'Authorization: Bearer YOUR_API_KEY'
```

Retrieve a single wallet by ID:

```bash [cURL]
curl https://api.blindpay.com/v1/instances/in_000000000000/customers/re_000000000000/blockchain-wallets/bw_000000000000 \
  --header 'Authorization: Bearer YOUR_API_KEY'
```

Both return the [response fields](#response-fields) above. `name` and `network` can come back `null` on a small number of wallets created before BlindPay required those fields; treat them as optional when reading the response.

## Remove a blockchain wallet

```bash [cURL]
curl --request DELETE \
  --url https://api.blindpay.com/v1/instances/in_000000000000/customers/re_000000000000/blockchain-wallets/bw_000000000000 \
  --header 'Authorization: Bearer YOUR_API_KEY'
```

This is a soft delete: the wallet stops appearing in list and retrieve calls and can no longer be used as a payin or payout target, but the record itself is retained. No webhook fires on deletion, only [`blockchainWallet.new`](#webhooks) fires on creation.

**Warning:**

If the wallet is still set as `blockchain_wallet_id` on a [virtual account](../virtual-accounts/virtual-accounts.md) that isn't deleted or rejected, deletion fails with `wallet_attached_to_virtual_account`. Delete the virtual account first.

## Fund a test wallet with USDB

On a development instance you can mint [USDB](../kb/supported-chains.md), BlindPay's test stablecoin, straight into a wallet instead of routing a test payin through it. This only works on `stellar_testnet` and `solana_devnet`; there is no equivalent for EVM testnets or Tron.

**Note:**

This is a devnet/testnet-only tool for exercising payouts and balance checks in development. It has no production equivalent, since USDB has no mainnet deployment.

You need the Stellar or Solana address you want to fund. It does not have to already be registered as a blockchain wallet on BlindPay.

### Stellar: create a trustline, then mint

Stellar requires an account to explicitly opt in to holding an asset before it can receive any. USDB on Stellar also requires issuer authorization, so minting is a two-step process.

### Create the trustline transaction

```bash [cURL]
curl --request POST \
  --url https://api.blindpay.com/v1/instances/in_000000000000/create-asset-trustline \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
    "address": "YOUR_STELLAR_WALLET_ADDRESS"
  }'
```

The response includes an unsigned `changeTrust` XDR for the USDB testnet asset. Sign it with the wallet's own Stellar key before continuing; you do not need to submit it to the network yourself.

### Mint USDB

Call mint with the signed XDR. BlindPay submits the trustline transaction, waits for it to settle, then mints the amount to the account:

```bash [cURL]
curl --request POST \
  --url https://api.blindpay.com/v1/instances/in_000000000000/mint-usdb-stellar \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
    "address": "YOUR_STELLAR_WALLET_ADDRESS",
    "amount": "100",
    "signedXdr": "YOUR_SIGNED_XDR"
  }'
```

`signedXdr` is optional: if you already submitted the trustline transaction yourself, omit it and call this endpoint with just `address` and `amount`.

| Error | Meaning |
| --- | --- |
| `blockchain_wallet_address_missing` | `address` was empty. |
| `trustline_not_found` | The account has no USDB trustline yet. Call `create-asset-trustline`, sign it, and retry. |
| `trustline_not_authorized` | The trustline exists but issuer authorization failed. |
| `trustline_full` | The trustline's limit is already reached; it cannot accept more USDB. |
| `asset_issuer_not_found` | The USDB issuer account could not be found. |
| `mint_usdb_failed` | Any other minting failure. |

### Solana: mint directly

Solana needs no trustline step; the associated token account is created automatically.

```bash [cURL]
curl --request POST \
  --url https://api.blindpay.com/v1/instances/in_000000000000/mint-usdb-solana \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
    "address": "YOUR_SOLANA_WALLET_ADDRESS",
    "amount": "100"
  }'
```

`blockchain_wallet_address_missing` (400) if `address` is empty, `mint_usdb_solana_failed` (400) for any other minting failure.

## Webhooks

| Event | Fires when |
| --- | --- |
| `blockchainWallet.new` | A blockchain wallet is successfully created |
| `blockchainWallet.update` | The self-custody answer of a wallet is saved |

See [Webhooks](../essentials/webhooks.md) for delivery and signature verification.

## Related

- [Managed wallet](../wallets/wallets.md): a BlindPay-custodied alternative that needs no customer signature
- [Payin with blockchain wallet](payin-blockchain-wallet.md): use a blockchain wallet as the payin delivery target
- [Payouts](../payouts/payouts.md): authorize a payout from a blockchain wallet, per network
- [Supported chains](../kb/supported-chains.md): full chain and token matrix
- [Webhooks](../essentials/webhooks.md): event delivery and signature verification
