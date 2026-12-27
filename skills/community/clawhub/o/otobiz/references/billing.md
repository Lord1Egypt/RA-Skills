# Prices and adding funds

<!-- Generated. Do not edit by hand. -->

When the person says "how much does a connection cost", "add to my balance", "what did I use this month", or a tool stopped with a payment answer.

The rules in [SKILL.md](../SKILL.md) come first.

## Prices, and links the owner opens to pay

1. `get_billing_prices`: The one price list: a connected account's slot by slot number (`connections.ladder`, for `slotDays`); the free start; branding removal; each action; X and app rates; the amounts funds can be added in. Quote prices only from it; it never shows the service fee, which the add-funds page adds. `get_billing_x_pricing` has X's full table. Where the person pays in their own currency, every figure's `local` is in it and `shownCurrency` names it.
2. `get_billing`: Read the balance's state, how many days it lasts and what to do now (`notices`).
3. `get_billing_balance`: Money left now and the amounts funds can be added in: `topUp.minMinor` to `topUp.maxMinor`.
4. `get_usage`: What was spent: this calendar month by default (`range`), by product, with `groupBy=brand` or `connection` for who spent it.
5. `create_billing_checkout`: A link the owner pays on: `kind: topup` and `amountMinor` in US cents of whole dollars (the person's amount times 100), within `topUp.minMinor` to `topUp.maxMinor` of `get_billing_balance`. Give them the link; nothing is charged until they pay on that page, which shows the service fee and tax. When any tool stops for funds, its answer carries the link the same way: give it and say what it pays for.
6. `get_billing_checkout`: Once they say they are paying: `wait: true` with the link's `id` answers as soon as it is paid, failed or expired; still pending, call it again. `nextStep` is what to do next.
