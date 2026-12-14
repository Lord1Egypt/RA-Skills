# Output schema

**customers.csv**: `customer_id`, `segment` (student, salaried, self_employed, retiree, affluent), `age`,
`monthly_income`, `credit_score` (300–850, correlated with income and age), `home_country`, `customer_since`.

**accounts.csv**: `account_id`, `customer_id`, `type` (checking, credit_card), `opened`, `credit_limit` (cards).

**transactions.csv**

| Column | Meaning |
|---|---|
| `transaction_id` | `T` + 9 digits, in time order |
| `account_id`, `customer_id` | Links to the tables above |
| `timestamp` | `YYYY-MM-DD HH:MM:SS` |
| `amount` | Positive; see `direction` |
| `direction` | `debit` or `credit` |
| `category` | groceries, restaurants, fuel, online_retail, electronics, travel, entertainment, healthcare, utilities, atm_withdrawal, cash_advance, gift_cards, p2p_out, p2p_in, transfer_out, transfer_in, salary, rent_mortgage, subscription |
| `channel` | card_present, ecommerce, atm, ach, wire, p2p |
| `merchant_id` | Card and ATM transactions; popular merchants recur (Zipf) |
| `merchant_country`, `ip_country` | Home country code or `XX` (foreign) |
| `device_id` | E-commerce and P2P; some customers add a second device during the period |
| `counterparty_id` | Transfers and P2P |
| `is_fraud`, `fraud_type`, `fraud_case_id` | Labels (0/empty for normal rows) |

**fraud_cases.csv**: `fraud_case_id`, `customer_id`, `fraud_type`, `start`.
