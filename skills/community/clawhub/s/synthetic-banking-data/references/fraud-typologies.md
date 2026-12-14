# Fraud typologies and the signals they leave

| Type | Share of cases | What happens | Signals a detector should use |
|---|---|---|---|
| `card_testing` | 25 % | 5–20 tiny e-commerce charges ($0.50–$5) minutes apart at mostly unfamiliar merchants, foreign IP, new device; then one large electronics purchase | Burst count in 10–30 min, many sub-$5 charges, new device, foreign IP |
| `card_not_present` | 25 % | 2–5 high-value online purchases (electronics, gift cards, retail) abroad within hours | Amount far above the customer's norm, foreign merchant/IP, new device |
| `account_takeover` | 15 % | New device and foreign IP; a $1 test P2P payment, then 2–4 wires draining 30–80 % of monthly income each | New device + foreign IP, first-time payees, outflow vs income |
| `money_mule` | 15 % | 4–11 incoming transfers from different senders over hours, then ~85–97 % sent out in one wire ~2.5 days later | Many distinct senders, outflow ≈ recent inflow, fast in-and-out |
| `bust_out` | 10 % | Card limit rapidly maxed with electronics, gift cards and cash advances over days | Utilisation over 7 days vs limit, cash-like categories; hard to catch per transaction |
| `atm_cashout` | 10 % | 6–14 round-amount ATM withdrawals abroad within an hour or two | ATM velocity, foreign location, round amounts |

Normal traffic also contains gift cards, transfers, cash advances, travel abroad, foreign IPs and new
devices, so no single field identifies fraud on its own (no label leakage). Typology shares are set in
`TYPOLOGIES` in the script.


## Money-laundering patterns (aml_patterns.py)

The eight patterns used by IBM's AMLSim and AMLworld. Bank accounts are the bank's own checking accounts; "X..."
accounts are at other banks.

| Pattern | Shape | What a monitoring system should notice |
|---|---|---|
| fan_out | one account receives a large sum (or many cash deposits under 10,000) and pays 4-8 accounts soon after | rapid outflow to many new payees after a large or structured inflow |
| fan_in | 4-8 accounts each send money to one account, which wires it out | many unrelated senders, then one large outbound wire |
| cycle | money passes through 4-8 accounts and returns to the first, a little less each hop | circular flow, near-equal amounts with a shrinking cut |
| scatter_gather | one account pays several intermediaries, who all pay the same final account | intermediaries with matching in/out amounts within hours or days |
| gather_scatter | several accounts pay one hub, which pays several others | a hub with many inflows then many outflows |
| bipartite | a group of senders each pay several of a group of receivers | dense transfers between two groups that rarely deal with others |
| stack | two bipartite layers in a row | layering through several groups of mules |
| random | a chain through several accounts that ends at another bank | a hop-by-hop path with shrinking amounts |
