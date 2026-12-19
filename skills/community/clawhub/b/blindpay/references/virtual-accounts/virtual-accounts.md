# Virtual accounts

Issue a virtual account (virtual bank account) that receives USD, EUR or GBP bank transfers and settles automatically to stablecoins like USDC or USDT in your customer's wallet.

Source: https://blindpay.com/docs/virtual-accounts

Your customer gets a real US bank account in their own name, with its own routing and account number. Anyone can send money to it like to any other bank account. Each deposit creates a [payin](../payins/payins.md). BlindPay converts the deposit and sends USDC or USDT (USDB on development instances) to the wallet you linked at creation. You do not build a checkout flow or show payment instructions. The account number is the integration.

**Note:**

How BlindPay fees are charged depends on the deposit amount: deposits below $100.00 accrue the fee to your invoice at the end of the billing cycle (`billing_fee_amount` on the payin), while deposits of $100.00 or more are charged at the time of the transaction, deducted from the amount delivered on-chain (`transaction_fee_amount`). See [Fees on deposits](#fees-on-deposits).

## How it works

Each virtual account belongs to one customer and settles to one blockchain wallet. A customer can hold more than one account. Give the routing and account number to the payer. Track each deposit through the payin it creates.

### Available account types

| Type | Payment methods | Countries | SLA |
| --- | --- | --- | --- |
| US (individuals and businesses) | ACH, Wire, SWIFT | US and foreign | 24 hours |
| US (businesses, foreign senders) | ACH, RTP, Wire, SWIFT | Foreign only | 3-5 business days |
| US (businesses, US senders) | ACH, Wire, SWIFT | US only | 3-5 business days |
| Colombia (Bre-B) | Bre-B | Colombia only | Instant |
| Mexico (SPEI CLABE) | SPEI | Mexico only | Instant |
| Europe and UK (IBAN) | SEPA (EUR), Faster Payments (GBP) | SEPA zone and UK | Contact BlindPay |

**Note:**

Named payouts: when a virtual account is issued to an end user, all payouts originating from that account are sent under the end user's name rather than a pooled or omnibus account name. This ensures the recipient sees the actual payer on incoming transfers and aligns with originator-information requirements for payment-rail compliance. These accounts can also send and collect third-party payments.

Colombia (Bre-B) and Mexico (SPEI CLABE) accounts are not named virtual accounts. Payers see a pooled recipient name instead of your customer's name, but each key or CLABE is unique to one customer, so every deposit is still credited to the right customer.

### Colombia (Bre-B) accounts

A Bre-B account gives your customer a permanent Bre-B key (for example `@BP000000000000`). Anyone with a Colombian bank account can send COP to it from their bank app, and the money lands in seconds. Each deposit creates a payin at the live COP rate and settles to the linked wallet like any other virtual account deposit.

- Only customers with a Colombian document qualify: individuals with a Colombian ID card and Colombian businesses with a NIT. One key per document.
- Each deposit is limited to about COP 12,000,000, depending on the payer's bank. For larger amounts, use a [PSE payin](../payins/payins.md).
- The account is active as soon as it is created: there is no compliance or bank review step.
- The response returns a `co` object with `co.bre_b.key` instead of `us`.
- This is not a named virtual account. Payers see our payment provider's registered name as the recipient in their bank app, not your customer's name, but the key is unique to this customer. That name is returned in `co.beneficiary.name`, so you can tell payers what to expect.
- Bre-B deposits cannot be reversed. Returning funds needs the sender's own Bre-B key or bank account details.
- A deposit to the key is always a new payin. It never pays an open PSE payin quote.

### Mexico (SPEI CLABE) accounts

A SPEI CLABE account gives your customer a permanent 18-digit CLABE. Anyone with a Mexican bank account can send MXN to it by SPEI, any time and any amount, without creating a payin quote first. Each deposit creates a `spei` payin at the live MXN rate and settles to the linked wallet like any other virtual account deposit.

- Available for customers of any country, individuals and businesses. One CLABE per customer, and a CLABE is never reassigned to someone else.
- The account is active as soon as it is created: there is no compliance or bank review step.
- The response returns an `mx` object with `mx.spei.clabe` instead of `us`.
- This is not a named virtual account. Payers see `BLINDPAY LLC` as the recipient in their bank app, not your customer's name, but the CLABE is unique to this customer. That name is returned in `mx.beneficiary.name`.
- A deposit to the CLABE is always a new payin. It never pays an open SPEI payin quote, and one-time SPEI payins from quotes keep working as before.

### Europe and UK (IBAN) accounts

A `cj` account gives your customer one GB IBAN that receives both EUR over SEPA and GBP over Faster Payments. Each deposit creates a payin (`sepa` or `faster_payments`), is converted from EUR or GBP to the linked stablecoin at the live rate, and settles to the linked wallet like any other virtual account deposit. To lock a rate first, create a `sepa` or `faster_payments` [payin quote](../payins/payins.md#payment-methods): a deposit for exactly its `sender_amount` within 48 hours completes that payin at the quoted rate.

- Available on every instance, for individuals and businesses.
- The customer must meet the same requirements as a `jpmorgan` account: `account_purpose` and `source_of_wealth`, plus `tax_id`, `occupation`, ID document and selfie, proof of address and source of funds document for individuals, or `business_type`, `business_description`, `business_industry`, `estimated_annual_revenue`, incorporation, proof of address and source of funds documents and at least one fully documented owner for businesses. Anything missing fails with `missing_required_fields` (or `vm_business_no_ubo_registered` / `vm_business_ubo_missing_required_fields` for owners).
- On top of that, the customer needs a full address, and BlindPay reads the ID document number and expiration date from the customer's KYC; businesses also need every owner's ID document. Anything missing fails with `cj_customer_fields_required`, listing the missing fields in `errors`.
- The response returns an `eu` object instead of `us`: `eu.sepa` (`iban`, `bic`), `eu.faster_payments` (`sort_code`, `account_number`), `eu.beneficiary.name` and `eu.receiving_bank`. The deposit details are empty until the account is `approved`.
- This is a named account: payers see your customer's name as the beneficiary. The receiving bank shown to payers is `Clear Junction Limited`.
- On a development instance the account is approved at once with a mock IBAN that no real bank recognizes. Use the [deposit simulator](#simulate-a-deposit-on-a-development-instance) instead.

### Fees on deposits

Every deposit is processed regardless of size, including $0.01 account-verification micro-deposits, and always delivers at least $0.01 of stablecoin to the linked wallet. Where the BlindPay fee lands depends on the deposit amount:

| Deposit amount | BlindPay fee | Field on the payin |
| --- | --- | --- |
| Below $100.00 | Accrued to your invoice, charged at the end of the billing cycle | `billing_fee_amount` |
| $100.00 or more | Charged at the time of the transaction, deducted from the delivered amount | `transaction_fee_amount` |

Instances configured for end-of-month billing accrue the fee to `billing_fee_amount` for every deposit, regardless of amount.

If a [partner fee](../essentials/partner-fees.md) applies to the account, it is collected from what remains after any transaction-time deduction, capped so the deposit always delivers at least $0.01. On small deposits this can mean partial collection (for example, a $5.00 fee on a $5.00 deposit collects $4.99) or none at all on micro-deposits.

### Approval process

After a virtual account is created via the API, it goes through a two-stage review:

1. **Compliance review.** The virtual account starts in `pending_review` status while BlindPay's compliance team reviews the application.
2. **Bank review.** Once compliance approves, the account moves to `verifying` while BlindPay's banking partner does final approval.

On `jpmorgan` and `cj` accounts, a customer that compliance has already cleared through [virtual account pre-approval](../essentials/customers.md#virtual-account-pre-approval) skips the first stage: the account is created directly in `verifying`.

Issuance SLAs vary by account type, see the table above. Approval is not guaranteed at either stage: both BlindPay's compliance team and the banking partner reserve the right to reject an application. On a development instance, virtual accounts skip both stages and are created directly in `approved` status.

**Note:**

On a development instance, `routing_number` and `account_number` are not real bank numbers. `routing_number` is always `110000000`, and `account_number` is a fake 12-digit number derived from the virtual account's `id`, so the same account always gets the same number across requests and across the `ach`, `wire`, and `rtp` rails. No real bank recognizes either value; they exist so you can build and test webhook handling before switching to production. Production accounts get real, bank-issued routing and account numbers instead.

### Statuses

The status is in the `kyc_status` field.

| Status | Description |
| --- | --- |
| `pending_review` | The virtual account has been created and is awaiting compliance review. |
| `verifying` | Compliance approved. The virtual account has been submitted to the bank. |
| `approved` | The bank has approved the virtual account. It is now active, with real routing and account numbers, and the `virtualAccount.complete` webhook has fired. |
| `rejected` | The virtual account was rejected during compliance or bank review. |

**Warning:**

A customer can't have two non-deleted, non-rejected virtual accounts on the same `banking_partner`, with one exception: on `jpmorgan`, a customer can hold multiple virtual accounts at once, since each corresponds to a separate sub-account with BlindPay's banking partner. For every other banking partner, create a new customer, delete the existing account, or wait for a rejection before retrying.

## Retrieve and update a virtual account

`GET /instances/{instance_id}/customers/{customer_id}/virtual-accounts` lists a customer's virtual accounts, and `GET /instances/{instance_id}/customers/{customer_id}/virtual-accounts/{id}` returns one.

`PUT /instances/{instance_id}/customers/{customer_id}/virtual-accounts/{id}` changes where deposits are delivered:

```bash [cURL]
curl --request PUT \
  --url https://api.blindpay.com/v1/instances/in_000000000000/customers/re_000000000000/virtual-accounts/va_000000000000 \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
  "token": "USDC",
  "blockchain_wallet_id": "bw_000000000000"
}'
```

| Field | Required | Notes |
| --- | --- | --- |
| `token` | yes | `USDC` or `USDT` on production, `USDB` on development |
| `blockchain_wallet_id` | yes | The wallet that receives the stablecoins (`bw_...`) |
| `partner_fee_id` | no | Omit it to leave the partner fee unchanged, or send `null` to clear it back to the instance default. See [partner fees](../essentials/partner-fees.md) |

The response is `{ "success": true }`.

## Simulate a deposit on a development instance

No real money reaches a development virtual account, so you trigger deposits yourself. Each simulator creates a payin exactly as a real deposit would: same fees, same `payin.new` and `payin.complete` webhooks, and USDB delivered to the linked wallet on its testnet. The payin completes in about 30 seconds.

| Account | Endpoint | `amount` unit |
| --- | --- | --- |
| US (`jpmorgan`) | `POST /v1/instances/{instance_id}/customers/{customer_id}/virtual-accounts/{id}/simulate-us-deposit` | USD cents |
| Colombia (Bre-B) | `POST /v1/instances/{instance_id}/customers/{customer_id}/virtual-accounts/{id}/simulate-breb-deposit` | COP cents |
| Mexico (SPEI CLABE) | `POST /v1/instances/{instance_id}/customers/{customer_id}/virtual-accounts/{id}/simulate-spei-deposit` | MXN cents |
| Europe and UK (`cj`) | `POST /v1/instances/{instance_id}/customers/{customer_id}/virtual-accounts/{id}/simulate-eu-deposit` | EUR cents (`sepa`) or GBP cents (`faster_payments`) |

```bash [cURL]
curl --request POST \
  --url https://api.blindpay.com/v1/instances/in_000000000000/customers/re_000000000000/virtual-accounts/va_000000000000/simulate-us-deposit \
  --header 'Authorization: Bearer YOUR_API_KEY' \
  --header 'Content-Type: application/json' \
  --data '{
    "amount": 99999,
    "rail": "ach",
    "sender_name": "John Doe"
  }'
```

The response is `{ "success": true }`. The deposit is processed asynchronously: list the customer's payins or wait for the `payin.new` webhook to get the payin.

| Field (US) | Required | Description |
| --- | --- | --- |
| `amount` | Yes | Deposit amount in cents. `99999` is USD 999.99. |
| `rail` | No | `ach` (default) or `wire`. Sets the payin's `payment_method` and the fee tier. |
| `sender_name` | No | Name of the simulated payer. Defaults to `Development Sender`. |
| `sender_account_number` | No | Payer account number, 4 to 17 digits. |
| `sender_routing_number` | No | Payer ABA routing number, 9 digits. |
| `deposit_id` | No | Reuse a value to replay the same deposit. A replay never creates a second payin. Omit it for a new deposit. |

| Field (Europe and UK) | Required | Description |
| --- | --- | --- |
| `amount` | Yes | Deposit amount in cents of the rail currency. `100000` is EUR 1,000.00 on `sepa`, GBP 1,000.00 on `faster_payments`. |
| `rail` | No | `sepa` (default, EUR to the IBAN) or `faster_payments` (GBP to the sort code and account number). Sets the payin's `payment_method` and currency. |
| `sender_name` | No | Name of the simulated payer. Defaults to `Development Sender`. |
| `sender_iban` / `sender_bic` | No | Payer IBAN and BIC, `sepa` only. |
| `sender_sort_code` / `sender_account_number` | No | Payer sort code (6 digits) and account number (8 digits), `faster_payments` only. |
| `deposit_id` | No | Reuse a value to replay the same deposit. A replay never creates a second payin. Omit it for a new deposit. |

**Warning:**

The simulators only work on development instances, and only on virtual accounts that settle `USDB` to a wallet on a testnet. Any other request is refused with `400`: `us_simulation_requires_development_instance` (or the matching code for Bre-B and SPEI, and `simulated_deposit_requires_development_instance` for Europe and UK) on a production instance, `development_instances_only_support_USDB` for another token, and `development_instances_only_support_testnet_networks` for a mainnet wallet. They are not part of the generated SDKs; call them over HTTP.

## Frequently asked questions

**What is a stablecoin virtual account?** A dedicated bank account issued in your customer's name whose incoming bank deposits (ACH, wire, or SWIFT) are automatically converted to stablecoins like USDC or USDT and delivered to a linked wallet.

**How do I create a virtual account for USDC?** Create a customer that has completed KYC, link a wallet as the settlement destination, and call the virtual accounts API. See [Create a virtual account](virtual-accounts-create.md) for the full request.

**Can a virtual account receive international payments?** Yes. US virtual accounts accept ACH, wire, and SWIFT transfers from US and foreign senders, depending on the account type.

**How much does a stablecoin virtual account cost?** Deposits generate payins; BlindPay fees on deposits below $100.00 are charged on your monthly invoice, and deposits of $100.00 or more are charged at the time of the transaction.

## Next

- [Create a virtual account](virtual-accounts-create.md): prerequisites, required fields, the create request, and webhooks.

## Related

- [Bank transfer in](../payins/payins.md)
- [Blockchain wallets](../payins/blockchain-wallets.md)

**Advanced flavor (stablecoin and blockchain mechanics)**

- [Offramp wallets](../payouts/offramp-wallets.md): the mirror of a virtual account, a deposit address whose incoming stablecoin pays out as fiat

- [Knowledge base: virtual account requirements](../kb/virtual-accounts.md)
- [Learn: webhooks](../essentials/webhooks.md)
