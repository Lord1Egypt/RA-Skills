# Input fields

One record per form, business and year. Amounts are as shown on the return (a loss is negative). Leave out
what the return doesn't have. JSON (one list per form) or CSV with the columns `year,form,business,field,value`;
`python3 scripts/cash_flow_1084.py --template schedule_c,k1_1120s,form_1120s` prints a JSON template, with the
decision fields below set to their defaults.

Any record can carry a `note` (for example why an item is nonrecurring, or that a figure is a sensitivity run); notes
are printed under "Notes from the file" in the report. A top-level `note` is printed there too.

Line numbers are those of the 2024 and 2025 IRS forms; check them against the return in hand.

## Form 1040, Schedule 1 (`form_1040`)

`schedule1_line3` (business income), `schedule1_line5` (rental, royalties, partnerships, S corporations),
`schedule1_line6` (farm income). Give them: the analysis stops if they show income that no schedule explains,
and checks that the Schedule C net profits add up to line 3.

## W-2 from own business (`w2`)

| Field | 1084 line | Item | Tax-return line |
|---|---|---|---|
| `wages` | 1 | W-2 wages from the borrower's own business | W-2 box 5 (Medicare wages), employer EIN matching the business return |

Also: `ein_matches` (yes/no: the W-2 employer is the borrower's business).

## Schedule B (`schedule_b`)

| Field | 1084 line | Item | Tax-return line |
|---|---|---|---|
| `interest` | 2a | Interest from the borrower's own business | Schedule B, Part I |
| `dividends` | 2b | Dividends from the borrower's own business | Schedule B, Part II |

## Schedule C (`schedule_c`)

| Field | 1084 line | Item | Tax-return line |
|---|---|---|---|
| `net_profit` | 3a | Net profit or (loss) | Schedule C line 31 |
| `nonrecurring_other_income` | 3b | Nonrecurring other income (subtract) | Schedule C line 6 |
| `nonrecurring_other_loss` | 3b | Nonrecurring other loss (add back) | Schedule C line 6 |
| `depletion` | 3c | Depletion | Schedule C line 12 |
| `depreciation` | 3d | Depreciation | Schedule C line 13 |
| `mileage_depreciation` | 3d | Vehicle depreciation in the standard mileage rate | Schedule C line 44a business miles x the year's depreciation rate |
| `meals_excluded` | 3e | Non-deductible meals and entertainment (subtract) | Schedule C line 24b (the excluded portion) |
| `business_use_of_home` | 3f | Business use of home | Schedule C line 30 |
| `amortization_casualty` | 3g | Amortization or casualty loss | Schedule C line 27a / Part V (other expenses) |

Also: `business_miles` (Schedule C line 44a), `standard_mileage` (yes by default: the standard mileage rate was taken, so the vehicle depreciation add-back is business miles times that year's rate; no when actual expenses were deducted, whose depreciation is already on line 13), `meals_deductible` (line 24b; the excluded part is taken as equal to it unless `meals_excluded` is given).

## Schedule D (`schedule_d`)

| Field | 1084 line | Item | Tax-return line |
|---|---|---|---|
| `recurring_capital_gains` | 4a | Recurring capital gains from the business | Schedule D (with the business returns showing they recur) |

## Schedule E royalties (`schedule_e`)

| Field | 1084 line | Item | Tax-return line |
|---|---|---|---|
| `royalties` | 5a | Royalties received | Schedule E line 4 |
| `royalty_expenses` | 5b | Total expenses on royalties (subtract) | Schedule E line 20 |
| `royalty_depletion` | 5c | Depletion on royalties | Schedule E line 18 |

## Schedule F (`schedule_f`)

| Field | 1084 line | Item | Tax-return line |
|---|---|---|---|
| `net_farm_profit` | 6a | Net farm profit or (loss) | Schedule F line 34 |
| `nontaxable_coop_ccc` | 6b | Non-taxable part of recurring co-op and CCC payments | Schedule F lines 3a less 3b, 5a less 5c (if likely to continue) |
| `nonrecurring_other_income` | 6c | Nonrecurring other income (subtract) | Schedule F line 8 |
| `nonrecurring_other_loss` | 6c | Nonrecurring other loss (add back) | Schedule F line 8 |
| `depreciation` | 6d | Depreciation | Schedule F line 14 |
| `amortization_casualty_depletion` | 6e | Amortization, casualty loss or depletion | Schedule F line 32 (other expenses) |
| `business_use_of_home` | 6f | Business use of home | Form 8829 / Schedule F other expenses |

## Partnership K-1 (`k1_1065`)

| Field | 1084 line | Item | Tax-return line |
|---|---|---|---|
| `ordinary_income` | 7a | Ordinary income or (loss) | Schedule K-1 (Form 1065) box 1 |
| `net_rental` | 7b | Net rental real estate and other net rental income or (loss) | Schedule K-1 (Form 1065) boxes 2 and 3 |
| `guaranteed_payments` | 7c | Guaranteed payments to the partner | Schedule K-1 (Form 1065) box 4c (two-year history required) |

Also: `ownership_pct` (K-1 Part II, item J, ending), `distributions` (box 19, code A), `guaranteed_payments_history` (yes when two years of receipt are documented).

## Form 1065 (`form_1065`)

| Field | 1084 line | Item | Tax-return line |
|---|---|---|---|
| `other_partnership_income` | 8a | Ordinary income from other partnerships (subtract) | Form 1065 line 4 |
| `other_partnership_loss` | 8a | Ordinary loss from other partnerships (add back if it won't continue) | Form 1065 line 4 |
| `nonrecurring_other_income` | 8b | Nonrecurring other income (subtract) | Form 1065 line 7 |
| `nonrecurring_other_loss` | 8b | Nonrecurring other loss (add back) | Form 1065 line 7 |
| `depreciation` | 8c | Depreciation | Form 1065 line 16c |
| `depreciation_8825` | 8c | Depreciation on rental real estate | Form 8825 line 14 |
| `depletion` | 8d | Depletion | Form 1065 line 17 |
| `amortization_casualty` | 8e | Amortization or casualty loss | Form 1065 line 21 statement |
| `notes_payable_lt1yr` | 8f | Mortgages and notes payable in less than 1 year (subtract) | Form 1065 Schedule L line 16, column (d) |
| `travel_entertainment_nondeductible` | 8g | Non-deductible travel and entertainment (subtract) | Form 1065 Schedule M-1 line 4b |

Also, from Schedule L, end of year (column (d)), for the liquidity ratio:
- `current_assets`: lines 1 to 6 added up (cash; receivables less the allowance for bad debts; inventories; U.S.
  government obligations; tax-exempt securities; other current assets);
- `inventory`: line 3;
- `current_liabilities`: lines 15 to 17 on Form 1065 (accounts payable; notes payable in under a year; other current
  liabilities), lines 16 to 18 on Forms 1120-S and 1120.

And `inventory_reliant` (yes for the quick ratio), `notes_roll_over` (yes when the short-term notes roll over or are
covered by liquid assets; no by default, so they are deducted and listed in the conditions).

## S corporation K-1 (`k1_1120s`)

| Field | 1084 line | Item | Tax-return line |
|---|---|---|---|
| `ordinary_income` | 9a | Ordinary income or (loss) | Schedule K-1 (Form 1120-S) box 1 |
| `net_rental` | 9b | Net rental real estate and other net rental income or (loss) | Schedule K-1 (Form 1120-S) boxes 2 and 3 |

Also: `ownership_pct` (K-1 Part II, item G), `distributions` (box 16, code D).

## Form 1120-S (`form_1120s`)

| Field | 1084 line | Item | Tax-return line |
|---|---|---|---|
| `nonrecurring_other_income` | 10a | Nonrecurring other income (subtract) | Form 1120-S line 5 |
| `nonrecurring_other_loss` | 10a | Nonrecurring other loss (add back) | Form 1120-S line 5 |
| `depreciation` | 10b | Depreciation | Form 1120-S line 14 |
| `depreciation_8825` | 10b | Depreciation on rental real estate | Form 8825 line 14 |
| `depletion` | 10c | Depletion | Form 1120-S line 15 |
| `amortization_casualty` | 10d | Amortization or casualty loss | Form 1120-S line 20 statement |
| `notes_payable_lt1yr` | 10e | Mortgages and notes payable in less than 1 year (subtract) | Form 1120-S Schedule L line 17, column (d) |
| `travel_entertainment_nondeductible` | 10f | Non-deductible travel and entertainment (subtract) | Form 1120-S Schedule M-1 line 3b |

Also: same as Form 1065.

## Form 1120 (`form_1120`)

| Field | 1084 line | Item | Tax-return line |
|---|---|---|---|
| `taxable_income` | 11a | Taxable income | Form 1120 line 30 |
| `total_tax` | 11b | Total tax (subtract) | Form 1120 line 31 |
| `nonrecurring_gains` | 11c | Nonrecurring gains (subtract) | Form 1120 lines 8 and 9 |
| `nonrecurring_losses` | 11c | Nonrecurring losses (add back) | Form 1120 lines 8 and 9 |
| `nonrecurring_other_income` | 11d | Nonrecurring other income (subtract) | Form 1120 line 10 |
| `nonrecurring_other_loss` | 11d | Nonrecurring other loss (add back) | Form 1120 line 10 |
| `depreciation` | 11e | Depreciation | Form 1120 line 20 |
| `depletion` | 11f | Depletion | Form 1120 line 21 |
| `amortization_casualty` | 11g | Amortization or casualty loss | Form 1120 line 26 statement |
| `nol_special_deductions` | 11h | Net operating loss and special deductions | Form 1120 line 29c |
| `notes_payable_lt1yr` | 11i | Mortgages and notes payable in less than 1 year (subtract) | Form 1120 Schedule L line 17, column (d) |
| `travel_entertainment_nondeductible` | 11j | Non-deductible travel and entertainment (subtract) | Form 1120 Schedule M-1 line 5c |
| `dividends_paid_to_borrower` | 11l | Dividends paid to the borrower (subtract) | Form 1040 Schedule B (avoids counting them twice) |

Also: `ownership_pct` (income is used only at 100%), `notes_roll_over` (as for Form 1065).
