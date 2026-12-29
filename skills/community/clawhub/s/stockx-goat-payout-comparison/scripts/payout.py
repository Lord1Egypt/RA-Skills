#!/usr/bin/env python3
"""What a seller keeps from one sneaker sale, for each marketplace. Best payout first.

    python payout.py 220 --country ES
    python payout.py 220 --country ES --cost 160

Python 3.8 or later, no packages. The figures come from data.csv in the same folder.
"""
import argparse
import csv
from collections import defaultdict
from pathlib import Path

# The fees are a percentage plus a fixed amount between these prices. Outside them, minimum fees and
# price thresholds change the result, and the table has no figure.
LOW, HIGH = 150, 500


def payouts(price, country, path=Path(__file__).with_name("data.csv")):
    if not LOW <= price <= HIGH:
        raise ValueError(f"The table covers sales from {LOW} to {HIGH} EUR. "
                         "Use https://restock.gg/tools/marketplace-fee-index for other prices.")
    points = defaultdict(dict)
    with open(path, newline="", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            if row["seller_country"] == country and row["payout_eur"]:
                points[row["marketplace"], row["variant"], row["fees_checked"]][float(row["sale_price_eur"])] = float(row["payout_eur"])
    result = []
    for (site, variant, checked), known in points.items():
        prices = sorted(known)
        left = max(p for p in prices[:-1] if p <= price)
        right = prices[prices.index(left) + 1]
        value = known[left] + (known[right] - known[left]) * (price - left) / (right - left)
        result.append((site, variant, round(value, 2), checked))
    return sorted(result, key=lambda row: -row[2])


def main():
    parser = argparse.ArgumentParser(description="Compare the payout of one sneaker sale on StockX, GOAT, eBay and more.")
    parser.add_argument("price", type=float, help="sale price in EUR, 150 to 500")
    parser.add_argument("--country", default="ES", choices=["ES", "DE", "FR", "IT", "NL", "GB", "US"], help="country of the seller")
    parser.add_argument("--cost", type=float, help="what you paid for the pair, in EUR")
    args = parser.parse_args()
    try:
        rows = payouts(args.price, args.country)
    except ValueError as error:
        parser.error(str(error))
    for site, variant, value, checked in rows:
        profit = "" if args.cost is None else f"  profit {value - args.cost:8.2f}"
        print(f"{site + ' (' + variant + ')':34}{value:8.2f} EUR{profit}  fees checked {checked}")
    print("eBay: you pay the postage on top. WeTheNew: the price is an offer that WeTheNew accepts, not a buyer price.")


if __name__ == "__main__":
    main()
