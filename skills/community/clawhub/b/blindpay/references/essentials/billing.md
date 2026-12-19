# Billing

How BlindPay charges for virtual accounts, transactions, and partner fees, and when invoices go out

Source: https://blindpay.com/docs/learn/billing

Production instances are billed under a monthly or annual plan, along with per-resource and per-transaction fees; see [pricing](https://blindpay.com/pricing) for details. There is no setup fee, and development instances are always free.

## Virtual accounts

Active US virtual accounts carry a monthly fee, charged on your invoice at the end of the billing cycle, not when the account is created.

**Note:**

All incoming deposits to a virtual account automatically generate a payin. You are billed for the virtual account itself (if applicable), and the transaction fee for each payin is shown in the payin quote before it executes.

See [virtual accounts](../virtual-accounts/virtual-accounts.md) for how to create and manage virtual accounts.

**Note:**

A virtual account deposit's BlindPay fee is charged one of two ways: deducted immediately from the deposit, or accrued to your end-of-month invoice instead. Deposits under $100.00 always accrue to the invoice, so the customer receives the small deposit in full rather than losing part of it to a fee. Instances on a charge-on-invoice billing configuration accrue every deposit's fee this way, regardless of amount. Contact BlindPay to change your instance's billing configuration.

## Fee schedule

See the flat and percentage fee BlindPay charges on each payment rail and blockchain network configured for your instance.

```bash [cURL]
curl --url https://api.blindpay.com/v1/instances/in_000000000000/billing/fees \
  --header 'Authorization: Bearer YOUR_API_KEY'
```

Requires the owner or admin role on the instance.

Each payment rail (`ach`, `domestic_wire`, `rtp`, `international_swift`, `pix`, `pix_safe`, `ted`, `ach_colombia`, `transfers_3`, `spei`, `sepa`, `faster_payments`) and blockchain network (`tron`, `ethereum`, `polygon`, `base`, `arbitrum`, `stellar`, `solana`) has its own fee object:

| Field | Meaning |
| --- | --- |
| `payin_flat` | Flat payin fee, in cents |
| `payin_percentage` | Payin fee, in basis points (`50` means 0.50%) |
| `payout_flat` | Flat payout fee, in cents |
| `payout_percentage` | Payout fee, in basis points |

`ted` can be `null` if that rail isn't configured for your instance. The response also carries a `yield` object with the [yield](https://blindpay.com/docs/yield) fee split (`blindpay_share_bps`, `partner_share_bps` and `partner_wallets`), or `null` when none is set.

## Transactions

Transaction fees vary by payment method and corridor, so BlindPay does not publish a flat rate card. Instead, every quote (payin, payout, or transfer) discloses the exact fee before you execute, so you always see the full breakdown before committing any funds.

The quote response includes:

| Field | Meaning |
| --- | --- |
| `sender_amount` | The amount the sender needs to send |
| `receiver_amount` | The amount the recipient receives |
| `partner_fee_amount` | The partner fee portion, if you have one configured |
| `flat_fee` | The flat fee portion, if any |
| `billing_fee_amount` | The BlindPay billing fee, charged via invoice at the end of the month |

Because the fee is locked into the quote at creation time, nothing changes between the quote and execution. If the quote expires before you execute, request a new one to get current pricing.

**Abstracted flavor (bank-rails framing, fiat-first API surface)**

For payins and payouts, `cover_fees` determines who absorbs the fee: `false` means your customer's recipient amount is reduced by the fee (the common case), `true` means the fee is added on top of what the sender pays. See [receive](../payins/payins.md) and [send](../payouts/payouts.md) for the full breakdown.

**Advanced flavor (stablecoin and blockchain mechanics)**

For payins, payouts, and transfers, `cover_fees` determines who absorbs the fee: `false` means the recipient amount is reduced by the fee (the common case), `true` means the fee is added on top of what the sender sends. See [payins](../payins/payins.md), [payouts](../payouts/payouts.md), and [send](../wallets/send.md) for the full breakdown.

## Plaid bank account fees

Connecting and checking bank accounts through Plaid has a per-request cost, charged on your invoice at the end of the billing cycle:

| Request | When it happens |
| --- | --- |
| Account verification (Plaid Auth) | Once per bank login the customer connects through Plaid, no matter how many accounts they pick |
| Ownership check (Plaid Identity Match) | Once per bank account created through [Plaid](../payouts/bank-accounts.md#connect-with-plaid), to confirm the customer owns it |
| [Balance check](../payouts/bank-accounts.md#check-the-balance) | Every successful balance request |

Connecting an account that is already connected costs nothing.

Plaid fees are always charged on top of your monthly minimum: they never count toward it, even when your transactions already cover the whole minimum. Each type appears as its own line on the invoice.

Failed requests and requests on development instances are never billed. An ownership check is billed even when the account fails it, because the bank still answered.

## Partner fees

You can add your own markup on top of BlindPay's fee using partner fees: a percentage and flat amount you configure per payment method, for payins and payouts, with optional different rates for smaller transactions. BlindPay collects it from your customers as transactions happen, and releases the accumulated balance to you on the 1st of the following month, net of your own BlindPay invoice for that cycle.

See [partner fees](partner-fees.md) for how to configure, track, and withdraw partner fee revenue.

## Development instances

Development instances never generate invoices. Virtual accounts, payins, payouts, transfers, and Plaid bank account connections and balance checks on a development instance are free to use while you build and test.

## Invoices

Invoices are generated at the end of each billing cycle and sent to the email address on your BlindPay account. Contact [support@blindpay.com](mailto:support@blindpay.com) to update your billing contact.

**Warning:**

If an invoice on a production instance goes unpaid, BlindPay suspends the instance: every route other than billing rejects requests with `400` and `instance_blocked` until the balance is settled. Pay the outstanding invoice, or contact [support@blindpay.com](mailto:support@blindpay.com), to restore access. Development instances are never suspended since they never generate invoices.

## Related

- [Partner fees](partner-fees.md): add a markup on transactions and withdraw monthly revenue
- [Instances](instances.md): dev vs production capabilities
- [Virtual accounts](../virtual-accounts/virtual-accounts.md): account types, fees, and approval stages
