---
name: ebay-sold-comps
description: Find what items sold for on eBay (sold comps) - median price, units sold and sell-through rate - for one item or for a CSV list of stock. Use when the user asks what something is worth, what it sold for on eBay, how fast it sells, or wants to price inventory from real sales in place of asking prices. Needs a Barcodes.gg API token.
---

# eBay sold comps

`scripts/ebay_sold.py` searches eBay sold listings through the Barcodes.gg API (Python 3.8 or later, no packages). It needs the environment variable `BARCODES_TOKEN`.
If the variable is not set, tell the user to make a token on https://barcodes.gg (250 test calls for 7 days, no payment method). Do not ask them to paste the token into the chat.

## One item

```sh
python scripts/ebay_sold.py "iphone 15 pro max 256gb" --condition used --site com
```

- Write the keyword as a seller writes the title: brand, model, capacity or number. Leave out words such as "cheap" or "authentic".
- Choose the eBay site of the user's country with `--site` (`com`, `co.uk`, `de`, `fr`, `it`, `es` and more). The price is in the currency of that site.
- Set `--condition` (`new`, `used`, `refurbished`, `parts`). A mix of new and used items gives a median that fits neither.
- For sneakers, use `--barcode` or `--style-code DD1391-100 --size "US 10"`.

## A list

1. Make a CSV with the columns `q`, `site`, `condition` and `min_price` (all parameter names of the script are possible). Keep the user's own columns: the result keeps them too.
2. Tell the user the number of searches. One row costs one call, and one account has 200 sold searches a day.
3. Run `python scripts/ebay_sold.py --file items.csv --csv comps.csv`.

## Check the result before you give a price

- Read the titles of the first sales. If they show parts, cases or another model, add `--min-price`, or put `-word` in the keyword, and search again.
- `sales_used` below 10: say that the price has few sales behind it.
- Use `median`, not `average` or `max`. `sell_through` is the sold listings divided by sold and unsold listings. A low value means that many sellers wait.
- These prices are before eBay fees, tax and shipping. Say so when the user asks for a profit.
- Give the date range (90 days by default) and the eBay site with each price.
