# Brazilian PSAV rules (PIX, TED and boleto)

Everything BlindPay checks on Brazilian rails under the Central Bank of Brazil rules for virtual asset service providers (PSAVs): KYC and KYB, wallets, flow of funds, what changes on December 25, 2026, and a FAQ.

Source: https://blindpay.com/docs/kb/brazil-psav-rules

## Summary

The Central Bank of Brazil regulates virtual asset service providers (PSAVs, the Brazilian name for VASPs). Under these rules, BlindPay must know who its customers are, who owns every wallet that sends or receives funds on a Brazilian rail, and why the funds move.

This page puts every Brazilian rule BlindPay applies in one place:

- **[KYC and KYB](#kyc-and-kyb):** Brazilian nationals (CPF) and businesses incorporated in Brazil (CNPJ) follow the [Brazil onboarding requirements](brazil-onboarding-requirements.md).
- **[Wallets](#wallets):** wallets used on **PIX, TED or boleto** declare the purpose of their transactions, and external wallets also declare who owns them.
- **[Checks](#what-blindpay-checks):** from **December 25, 2026 (00:00, São Paulo time)**, PIX, TED and boleto payments check the wallet. Until then, nothing is enforced.

**Other rails are never affected.** ACH, wire, RTP, SPEI, SWIFT, and every other rail keep working as before, whatever the customer's country.

## Why this is changing

The Central Bank of Brazil (Banco Central do Brasil) now regulates PSAVs and brings virtual asset operations into the Brazilian foreign exchange market.

For a stablecoin payment that settles in Brazil, this means BlindPay must be able to tell, for every operation:

- **Who the customer is:** verified identity and source of funds (KYC and KYB).
- **Who owns the wallet on the other side:** the customer's own wallet, the customer's account at a Brazilian or international exchange, or a third party (the Travel Rule).
- **Why the funds move:** the purpose of the transaction, using the same categories as the Brazilian foreign exchange market.

Transfers to or from self-custodied wallets have their own reporting rules. See [Self-custody wallets](self-custody-wallets.md).

## Timeline

| Date | What happens |
| --- | --- |
| February 2, 2026 | Central Bank of Brazil PSAV rules in force |
| December 15, 2026 | Wallet ownership and purpose fields available in the API and the dashboard. Nothing required yet |
| December 18, 2026 | New Brazilian customers must send the [onboarding fields](brazil-onboarding-requirements.md#onboarding-flow-updates) on create |
| December 25, 2026, 00:00 São Paulo time | PIX, TED and boleto payments check the wallet |

## Who is affected

Two different rules decide who is affected. **KYC depends on who the customer is. Wallet checks depend on the rail.**

| | KYC and KYB requirements | Wallet checks |
| --- | --- | --- |
| Brazilian national or business that uses PIX, TED or boleto | Yes | Yes |
| Brazilian national or business that only uses other rails (ACH, wire, SWIFT, ...) | Yes | No |
| Customer from another country that uses PIX, TED or boleto | No | Yes, for those payments only |
| Customer from another country that only uses other rails | No | No |

## KYC and KYB

Brazilian nationals (identified by their CPF, even when they live abroad) and businesses incorporated in Brazil (identified by their CNPJ) follow the [Brazil onboarding requirements](brazil-onboarding-requirements.md):

- **Restricted activities:** BlindPay cannot serve customers that provide virtual asset services without Central Bank authorization, move funds on behalf of third parties, or operate with cash.
- **Individuals:** identity document, selfie, proof of address, occupation, estimated annual revenue, account purpose, expected monthly volume, source of funds and source of wealth.
- **Businesses:** corporate documents, CNPJ registration, beneficial owners (25% or more) and a controlling person, proof of address, source of funds and wealth, and the virtual account data.
- **From December 18, 2026:** creating a Brazilian customer without these fields returns a validation error. Existing customers are not affected, but BlindPay may request missing data through an [RFI](information-requests.md).

The wallet rules below do not add any KYC step. A verified customer stays verified.

## Wallets

Every Brazilian payment moves stablecoins through a wallet. What each kind of wallet needs:

| Wallet | Who holds the keys | Needs for PIX, TED and boleto |
| --- | --- | --- |
| [Managed wallet](../wallets/wallets.md) | BlindPay | `payin_purpose` and `payout_purpose` |
| [Blockchain wallet](../payins/blockchain-wallets.md) (external) | The customer, an exchange or a third party | Ownership declaration (`owner_type` and the fields it needs) plus `payin_purpose` and `payout_purpose` |
| [Offramp wallet](../payouts/offramp-wallets.md) | BlindPay, one per bank account | `payout_purpose` |

### Ownership of external wallets

| `owner_type` | Meaning | Also required |
| --- | --- | --- |
| `self_custody` | The customer's own wallet, keys held by the customer (MetaMask, Ledger, Phantom) | Nothing else |
| `brazilian_psav` | The customer's account at a PSAV on the Central Bank list (Mercado Bitcoin, Foxbit) | `psav`, plus `exchange_name` when `psav` is `other` |
| `international_exchange` | The customer's account at an exchange outside Brazil (Binance, Kraken) | `exchange_name`, `country` |
| `third_party` | A wallet owned by someone other than the customer | `country`, `holder_type` (`individual` or `business`), `holder_relationship` (`same_economic_group` or `other`) |

### Purposes

`payin_purpose` says why funds arrive in the wallet, and `payout_purpose` why they leave it. Both take one of these values, based on the categories of the Brazilian foreign exchange market:

`purchase_or_sale_of_goods`, `import_of_goods`, `export_of_goods`, `business_services`, `computer_and_information_services`, `software_licensing`, `financial_services`, `business_consulting`, `advertising_and_marketing`, `commercial_commissions`, `other_technical_or_professional_services`, `other_services`, `international_travel`, `transfer_between_own_accounts`, `salary_or_payroll`, `family_maintenance`, `donation_or_transfer_without_consideration`, `reimbursement_within_same_economic_group`, `other_current_transfers`, `investment_in_virtual_assets`, `gaming_and_betting`, `other`.

How to declare all of this in the dashboard or the API: [Wallet ownership for PIX and TED](brazil-wallet-travel-rule.md).

## Flow of funds

### Payouts (stablecoins to PIX, TED or boleto)

```text
Sender wallet                          BlindPay                  Brazilian bank account
(managed wallet with both purposes,    converts to BRL    --->   PIX key, TED account,
 or a registered blockchain wallet     and pays out              or a boleto / PIX payable
 of the same customer, same network,
 with a complete declaration)
```

The sender must be one of:

1. A BlindPay managed wallet with `payin_purpose` and `payout_purpose`.
2. A blockchain wallet registered for the **same customer**, on the **same network**, with the **same address**, and a complete ownership declaration.

A wallet that belongs to someone else can still send, as long as the customer registers it and declares it as `third_party`.

### Offramp wallets (deposit to PIX or TED)

```text
Any wallet  --->  Offramp wallet (with payout_purpose)  --->  BlindPay  --->  PIX or TED bank account
```

The deposit has already arrived on-chain, so it is never refused. When the offramp wallet has no `payout_purpose`, the payout is held for compliance review instead of being paid.

### Payins (PIX to stablecoins)

```text
Payer's Brazilian bank  --PIX-->  BlindPay  --->  Receiving wallet
                                                  (managed wallet with both purposes,
                                                   or a blockchain wallet with a complete declaration)
```

This applies to PIX payin quotes and to PIX virtual accounts that deliver to a wallet.

## What BlindPay checks

From December 25, 2026 (00:00, São Paulo time):

| When | Check | If it fails |
| --- | --- | --- |
| Creating a payout to a PIX or TED bank account, or paying a boleto or PIX payable | Sender is a managed wallet with both purposes, or a registered blockchain wallet with a complete declaration | `400 sender_wallet_not_registered`, `400 sender_wallet_owner_info_missing` or `400 wallet_purpose_missing` |
| Creating a PIX payin quote | Receiving blockchain wallet has a complete declaration, or receiving managed wallet has both purposes | `400 payin_wallet_owner_info_missing` or `400 wallet_purpose_missing` |
| Creating or updating a PIX virtual account that delivers to a wallet | Same as payin quotes | Same as payin quotes |
| Creating an offramp wallet on a PIX or TED bank account | `payout_purpose` is sent | `400 offramp_wallet_purpose_missing` |
| A deposit arrives at an offramp wallet on a PIX or TED bank account | The offramp wallet has `payout_purpose` | The payout is created with status `on_hold` and waits for compliance review |

Checks run when the payout, payin quote, virtual account or offramp wallet is created, and when the offramp deposit arrives. Payout quotes are not checked.

## Before and after

| | Until December 24, 2026 | From December 25, 2026 |
| --- | --- | --- |
| PIX, TED or boleto payout from an unregistered wallet | Accepted | `400 sender_wallet_not_registered` |
| PIX, TED or boleto payout from a registered wallet without a declaration | Accepted | `400 sender_wallet_owner_info_missing` |
| PIX, TED or boleto payout from a managed wallet without purposes | Accepted | `400 wallet_purpose_missing` |
| PIX payin to a wallet without a declaration or purposes | Accepted | `400 payin_wallet_owner_info_missing` or `400 wallet_purpose_missing` |
| New offramp wallet on a PIX or TED account without `payout_purpose` | Accepted | `400 offramp_wallet_purpose_missing` |
| Deposit to an offramp wallet without `payout_purpose` | Paid as usual | Held (`on_hold`) until the purpose is set and compliance approves |
| Any payment on ACH, wire, RTP, SPEI, SWIFT or other non-Brazilian rails | Unchanged | Unchanged |
| New request fields | Optional | Optional in the schema. Only the checks above apply |

## Compliance holds

A payout held for compliance review has status `on_hold`, like any [on-hold transaction](on-hold-transactions.md). For an offramp deposit without `payout_purpose`:

1. Set the purpose with `PUT /v1/instances/{instance_id}/customers/{customer_id}/bank-accounts/{bank_account_id}/offramp-wallets/{id}`, or in the dashboard (**Bank Accounts**, then **Set purpose of payouts**).
2. BlindPay compliance reviews the payout. It cannot be approved while the purpose is missing.
3. Once approved, the payout continues and is paid to the bank account.

Set the purpose on your offramp wallets before December 25, 2026, and no payout is held for this reason.

## FAQ

### Does this affect customers that are not using Brazilian rails?

No. Only payments on PIX, TED and boleto are checked. Customers that never use Brazilian rails are not affected, wherever they are, including Brazilian customers that only use other rails.

### My customer is Brazilian but only uses USD rails. Do they need to do anything?

Not for wallets. Payments on ACH, wire, RTP, SWIFT and every other non-Brazilian rail are never checked. As a Brazilian national or business, they still follow the [Brazil onboarding requirements](brazil-onboarding-requirements.md) for KYC and KYB.

### Does anything break before December 25, 2026?

No. Every request keeps working exactly as before, and the new fields are optional. Use these days to declare the wallets your customers use on PIX, TED and boleto.

### What happens if I do nothing by December 25, 2026?

PIX, TED and boleto payouts from undeclared wallets return `400`, PIX payins to undeclared wallets return `400`, and deposits to offramp wallets without a purpose are held for compliance review. Everything on other rails keeps working.

### Do my customers need to go through KYC again?

No. The wallet declarations are not part of KYC and do not change a customer's status. Brazilian nationals and businesses follow the [Brazil onboarding requirements](brazil-onboarding-requirements.md). BlindPay may ask existing customers for missing data through an [RFI](information-requests.md).

### What is a PSAV?

A *prestadora de serviços de ativos virtuais*, the Brazilian name for a virtual asset service provider (VASP): an exchange, broker or custodian authorized by the Central Bank of Brazil, or with an authorization request in progress. BlindPay keeps the Central Bank list in the API: [`GET /v1/available/brazilian-psavs`](https://api.blindpay.com/reference#tag/available) returns every accepted `psav` value, with no authentication. If the customer's exchange is not listed, choose `other` and send its name in `exchange_name`.

### Can a payout be sent from a wallet that does not belong to my customer?

Yes. Register it for the customer and declare it as `third_party`, with the holder's country, type and relationship to the customer. BlindPay compliance may ask for more information about that relationship.

### Can I change a declaration later?

Yes, with `PATCH` on the blockchain wallet, or in the wallet's side pane in the dashboard. The merged result must be complete for its `owner_type`.

### Do I need to declare wallets used only on other rails?

No. Declare only the wallets used on PIX, TED or boleto.

### Are payout quotes checked?

No. The check runs when the payout is created. A quote created before December 25, 2026 and executed after it is checked when the payout is created.

### Why is a deposit to an offramp wallet held instead of refused?

The stablecoins are already in the offramp wallet when BlindPay sees them, so refusing would mean sending them back. Holding the payout lets you set the purpose and get it paid without a refund.

### Can I test this in a development instance?

Yes. Development instances follow the same dates, so the `400` errors appear there from December 25, 2026. Development payouts are simulated and skip compliance holds, so a held offramp deposit only happens in production.

### Do fees, limits or processing times change?

No.

### Is there a minimum amount?

No. The checks apply to every PIX, TED and boleto payment, whatever the amount. Thresholds apply only to the [self-custody reports](self-custody-wallets.md).

### Who should answer the ownership and purpose questions?

Your customer, who knows who owns the wallet and why the funds move. Collect the answers in your product and send them to BlindPay. The information must be true, accurate and complete.

## Related

- [Wallet ownership for PIX and TED](brazil-wallet-travel-rule.md) · [Brazil onboarding requirements](brazil-onboarding-requirements.md) · [Self-custody wallets](self-custody-wallets.md) · [On-hold transactions](on-hold-transactions.md)
- [Blockchain wallets](../payins/blockchain-wallets.md) · [Managed wallets](../wallets/wallets.md) · [Offramp wallets](../payouts/offramp-wallets.md)
