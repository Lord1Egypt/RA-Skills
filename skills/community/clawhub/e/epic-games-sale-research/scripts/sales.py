#!/usr/bin/env python3
"""Rank observed paid markdowns in one Epic catalogue search response."""
import argparse
import json
import sys
from fractions import Fraction


def rank(response, limit):
    if response.get("code") != 200:
        raise ValueError("expected a successful Crawlora response")
    elements = response["data"]["Catalog"]["searchStore"]["elements"]
    if not isinstance(elements, list):
        raise ValueError("expected an offer list")
    rows, seen, excluded = [], set(), 0
    for offer in elements:
        identity = (offer.get("namespace"), offer.get("id"))
        price = (offer.get("price") or {}).get("totalPrice") or {}
        original, current = price.get("originalPrice"), price.get("discountPrice")
        currency = price.get("currencyCode")
        decimals = (price.get("currencyInfo") or {}).get("decimals")
        if (not all(identity) or not isinstance(currency, str) or not currency
                or type(original) is not int or type(current) is not int
                or not 0 < current < original or type(decimals) is not int
                or not 0 <= decimals <= 6):
            excluded += 1
            continue
        if identity in seen:
            excluded += 1
            continue
        seen.add(identity)
        ratio = Fraction(original - current, original)
        rows.append((currency, decimals, ratio, {
            "title": offer.get("title"), "namespace": identity[0], "offer_id": identity[1],
            "offer_type": offer.get("offerType"), "currency": currency, "decimals": decimals,
            "original_minor": original, "current_minor": current,
            "markdown_percent": round(float(ratio * 100), 2),
        }))
    rows.sort(key=lambda r: (r[0], r[1], -r[2], r[3]["offer_id"]))
    groups = {}
    for currency, decimals, _, row in rows:
        key = f"{currency}/{decimals}"
        groups.setdefault(key, [])
        if len(groups[key]) < limit:
            groups[key].append(row)
    return {"groups": groups, "excluded_or_duplicate": excluded,
            "observed_offers": len(elements)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=5, help="Maximum offers per currency and scale")
    args = parser.parse_args()
    if not 1 <= args.limit <= 40:
        parser.error("limit must be between 1 and 40")
    try:
        result = rank(json.load(sys.stdin), args.limit)
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        parser.exit(2, f"Invalid response: {error}\n")
    json.dump(result, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
