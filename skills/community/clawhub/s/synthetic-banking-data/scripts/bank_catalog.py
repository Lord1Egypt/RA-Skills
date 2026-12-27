"""Data tables for gen_bank.py (moved out to keep the script small; edit them here)."""

# category: (log-mean amount, log-sd, direction, channel weights {channel: w}, hour profile)
DAY, EVE, WORK, ANY = "day", "evening", "work", "any"

CATS = {
    "groceries": (3.6, 0.6, "debit", {"card_present": .85, "ecommerce": .15}, DAY),
    "restaurants": (3.2, 0.6, "debit", {"card_present": .8, "ecommerce": .2}, EVE),
    "fuel": (3.8, 0.35, "debit", {"card_present": 1}, DAY),
    "online_retail": (3.9, 0.9, "debit", {"ecommerce": 1}, ANY),
    "electronics": (5.2, 0.8, "debit", {"card_present": .4, "ecommerce": .6}, DAY),
    "travel": (5.6, 0.9, "debit", {"ecommerce": .8, "card_present": .2}, ANY),
    "entertainment": (3.4, 0.7, "debit", {"card_present": .5, "ecommerce": .5}, EVE),
    "healthcare": (4.2, 0.8, "debit", {"card_present": .9, "ecommerce": .1}, WORK),
    "utilities": (4.6, 0.4, "debit", {"ach": 1}, WORK),
    "atm_withdrawal": (4.5, 0.6, "debit", {"atm": 1}, DAY),
    "p2p_out": (3.9, 0.9, "debit", {"p2p": 1}, ANY),
    "p2p_in": (3.9, 0.9, "credit", {"p2p": 1}, ANY),
    "gift_cards": (4.0, 0.6, "debit", {"card_present": .5, "ecommerce": .5}, DAY),
    "transfer_out": (6.4, 1.0, "debit", {"ach": .7, "wire": .3}, WORK),
    "transfer_in": (6.2, 1.0, "credit", {"ach": .7, "wire": .3}, WORK),
    "cash_advance": (5.3, 0.5, "debit", {"atm": 1}, DAY),
}

SEGMENTS = {  # share, age (mu, sd, lo, hi), monthly income log-mean/sd, tx/day, has card, category weights
    "student": (.15, (21, 2, 18, 27), (7.2, .4), 2.2, .5, {"groceries": 3, "restaurants": 4, "online_retail": 3, "entertainment": 3, "p2p_out": 3, "p2p_in": 2, "fuel": 1, "atm_withdrawal": 1}),
    "salaried": (.45, (38, 9, 23, 65), (8.3, .4), 2.6, .8, {"groceries": 5, "restaurants": 3, "fuel": 3, "online_retail": 3, "electronics": .4, "travel": .4, "entertainment": 2, "healthcare": .8, "utilities": .3, "atm_withdrawal": 1, "p2p_out": 1, "p2p_in": .5}),
    "self_employed": (.15, (44, 10, 25, 70), (8.4, .7), 3.0, .85, {"groceries": 4, "restaurants": 3, "fuel": 4, "online_retail": 3, "electronics": .7, "travel": .8, "entertainment": 1.5, "healthcare": .8, "utilities": .4, "p2p_out": 2, "p2p_in": 2}),
    "retiree": (.2, (71, 6, 62, 92), (7.8, .4), 1.6, .6, {"groceries": 6, "restaurants": 2, "fuel": 2, "online_retail": 1, "travel": .5, "healthcare": 2.5, "utilities": .4, "atm_withdrawal": 2, "p2p_out": .5}),
    "affluent": (.05, (52, 10, 30, 80), (9.4, .5), 3.4, .95, {"groceries": 4, "restaurants": 5, "fuel": 2, "online_retail": 4, "electronics": 1, "travel": 2, "entertainment": 3, "healthcare": 1, "utilities": .4, "p2p_out": 1}),
}

SYN = {"amount": "amount|transaction amount|transaction_amount|amt|value|betrag|montant|importe|importo|bedrag",
       "category": "category|merchant category|merchant_category|mcc description|spend category|kategorie|categorie|categoria",
       "timestamp": "timestamp|datetime|transaction date|transaction_date|date|posted|posted_at|created_at|booking date|buchungstag|fecha",
       "customer_id": "customer_id|customer id|customer|client_id|cust_id|account_id", "channel": "channel|payment method|payment_method|entry_mode",
       "direction": "direction|dr/cr|cr/dr|debit/credit|indicator", "debit": "debit|money out|paid out|withdrawal", "credit": "credit|money in|paid in|deposit"}
