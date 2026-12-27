# Example: an S corporation owner with a side business (invented)

Casey Morgan owns all of Morgan Electrical Services Inc (an S corporation) and draws a salary from it, and runs a
small photography business on Schedule C. `returns.json` holds the 2024 and 2025 figures, read from the returns:
- **Form 1040**: Schedule 1 lines 3 and 5.
- **W-2**: the wages from the company.
- **S corporation**: the K-1, and the Form 1120-S lines for depreciation and non-deductible travel.
- **Schedule C**: net profit, depreciation, meals and business miles.

```bash
python3 scripts/cash_flow_1084.py examples/scorp_owner/returns.json --out analysis
```

What `analysis.md` shows:
- **W-2 wages** $72,000 then $75,000: averaged, $6,125.00 a month.
- **Photography** $10,700 then $12,710 (net profit plus depreciation and, in 2025, 2,000 business miles at 33 cents,
  less the excluded half of meals): averaged, $975.42 a month.
- **The S corporation** $61,100 then $60,900 (K-1 income plus 100% of depreciation, less non-deductible travel).
  That is a 0.3% decline, and the Selling Guide doesn't allow a declining trend to be averaged. The worksheet gives
  $5,075.00 a month (2025) to use if the decline has stabilized, and leaves the call to the underwriter. It doesn't
  quietly use the $5,083.33 average.
- **Distributions** ($50,000 and $45,000) cover the K-1 income both years, so no liquidity test is needed.

Monthly qualifying income is **$12,175.42** if the underwriter accepts the S corporation's income as stabilized, or
$7,100.42 without it.
