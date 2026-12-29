#!/usr/bin/env python3
"""eBay sold prices from the command line, through the Barcodes.gg API.

    export BARCODES_TOKEN=...
    python ebay_sold.py "iphone 15 pro max 256gb" --condition used
    python ebay_sold.py --barcode 194502876062 --site de --csv sales.csv
    python ebay_sold.py --file examples/watchlist.csv --csv comps.csv

Python 3.8 or later. No packages. One answered search costs one API call.
"""
import argparse
import csv
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://barcodes.gg/api/v2/prices/sold"
# API parameter names. A watchlist file can hold a column for each of them.
PARAMS = ["q", "barcode", "style_code", "size", "site", "condition", "buying_format", "category",
          "min_price", "max_price", "days", "sort", "count"]
SUMMARY = ["currency", "median", "average", "min", "max", "average_shipping", "sales_used",
           "units_sold", "listings_sold", "listings_unsold", "sell_through", "sellers"]
LISTING = ["sold_at", "title", "price", "shipping", "total", "currency", "units_sold", "format", "bids", "url"]


def search(token, tries=4, **params):
    """Return the JSON answer of one search. Wait and try again after a 429 or a 503."""
    query = urllib.parse.urlencode({k: v for k, v in params.items() if v not in (None, "")})
    request = urllib.request.Request(f"{API}?{query}", headers={
        "Authorization": f"Bearer {token}", "Accept": "application/json", "User-Agent": "ebay-sold-prices-api/1"})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                answer = json.load(response)
            if answer.get("error"):
                raise SystemExit(f"No result: {answer.get('message') or answer}")
            return answer
        except urllib.error.HTTPError as error:
            body = error.read().decode("utf-8", "replace")[:300]
            wait = int(error.headers.get("Retry-After") or 5)
            # A long wait is the daily limit of the account. Do not sleep until midnight.
            if error.code not in (429, 503) or wait > 120 or attempt == tries - 1:
                raise SystemExit(f"HTTP {error.code}: {body}")
            time.sleep(wait)


def write_csv(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main():
    sys.stdout.reconfigure(errors="replace")  # A Windows console cannot print every title.
    parser = argparse.ArgumentParser(description="eBay sold prices for a keyword, a barcode or a style code.")
    parser.add_argument("q", nargs="?", help='keyword; put "-" before a word to leave it out')
    for name in PARAMS[1:]:
        parser.add_argument("--" + name.replace("_", "-"))
    parser.add_argument("--file", help="CSV watchlist, one search per row, with the parameter names as columns")
    parser.add_argument("--csv", help="write the result to this CSV file")
    parser.add_argument("--json", action="store_true", help="print the full answer")
    args = parser.parse_args()
    token = os.environ.get("BARCODES_TOKEN") or sys.exit("Set BARCODES_TOKEN. Make a token on https://barcodes.gg")

    if args.file:
        with open(args.file, newline="", encoding="utf-8-sig") as file:
            searches = list(csv.DictReader(file))
        rows = []
        for item in searches:
            answer = search(token, **{**{k: item.get(k) for k in PARAMS}, "count": 10})
            rows.append({**item, **answer["summary"]})
            print(f'{item.get("q") or item.get("barcode") or item.get("style_code")}: '
                  f'median {answer["summary"]["median"]} {answer["summary"]["currency"]}, '
                  f'{answer["summary"]["units_sold"]} units sold')
        if args.csv and rows:
            write_csv(args.csv, list(searches[0]) + SUMMARY, rows)
        return

    if sum(map(bool, (args.q, args.barcode, args.style_code))) != 1:
        parser.error("send exactly one of: a keyword, --barcode, --style-code")
    answer = search(token, **{k: getattr(args, k) for k in PARAMS})
    if args.json:
        print(json.dumps(answer, indent=2, ensure_ascii=False))
    else:
        for name in SUMMARY:
            print(f"{name:17}{answer['summary'].get(name)}")
        for sale in answer["results"][:10]:
            print(f"{sale['sold_at'][:10]}  {sale['price']:>9} {sale['currency']}  {sale['title'][:80]}")
    if args.csv:
        write_csv(args.csv, LISTING, answer["results"])


if __name__ == "__main__":
    main()
