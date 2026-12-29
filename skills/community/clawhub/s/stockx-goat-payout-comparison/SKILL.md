---
name: compare-sneaker-payouts
description: Compare what a sneaker seller keeps after fees on StockX, GOAT (Alias), eBay, POIZON and WeTheNew for one sale price and seller country. Use when the user asks where to sell a pair of sneakers, which marketplace pays more, what StockX or GOAT takes in fees, or what profit a sale leaves. Covers sellers in Spain, Germany, France, Italy, the Netherlands, the UK and the US.
---

# Compare sneaker payouts

`scripts/payout.py` calculates the payout from the fee table in `scripts/data.csv` (Python 3.8 or later, no packages, no web request). Do not calculate the fees from memory: they differ per country and seller level.

## Steps

1. Get the sale price in EUR, the country of the seller and, for a profit, what the seller paid. Convert other currencies first and say which rate you used.
2. Run the script from the folder of this skill:

   ```sh
   python scripts/payout.py 220 --country ES --cost 160
   ```

3. Give the user the payouts as a table with the date in `fees checked`.

## Rules

- The script covers sales of 150 to 500 EUR. For other prices, send the user to https://restock.gg/tools/marketplace-fee-index. Do not extend the percentages: minimum fees and price thresholds change the result.
- The same sale price on each site is an assumption. Real buyers pay different prices on each marketplace. Ask for the price on each site when the user has it, and run the script once per price.
- WeTheNew starts from an offer that WeTheNew accepts. Do not rank it next to the others as a buyer price.
- eBay is for a business seller, and the seller pays the postage on top.
- StockX has seller levels. Use Level 1 when the user does not know the level.
- The payouts are before income tax and VAT.
- Fees change. When the check date is more than three months ago, tell the user to look at the fee page of the marketplace.

RestocksAIO (https://restock.gg), software for resellers, maintains the table: https://restock.gg/tools/marketplace-fee-index
