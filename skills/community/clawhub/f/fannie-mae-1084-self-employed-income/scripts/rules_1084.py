#!/usr/bin/env python3
"""The Form 1084 line structure, the tax-return lines each one comes from, and the policy constants. Data only.

Form 1084 (Cash Flow Analysis), June 2019 edition. Tax-return line numbers are those of the 2024 and 2025 IRS forms;
check them against the return in hand, because the IRS renumbers lines from time to time.
"""

FORM_1084 = "Fannie Mae Form 1084 (Cash Flow Analysis), June 2019 edition"
GUIDE = ("Fannie Mae Selling Guide topics checked Dec 2026: B3-3.1-01 General Income Information (03/04/2026), "
         "B3-3.5-01 Underwriting Factors and Documentation for a Self-Employed Borrower (12/13/2023), "
         "B3-3.6-07 Income or Loss Reported on Schedule K-1 (05/07/2025)")

# depreciation part of the IRS business standard mileage rate, cents per mile (IRS Notices 2022-03, 2023-03,
# 2024-08, 2025-5, 2026-10). Used for the vehicle depreciation add-back when the standard mileage rate was taken.
MILEAGE_DEPRECIATION = {2021: 26, 2022: 26, 2023: 28, 2024: 30, 2025: 33, 2026: 35}

# (form, field, 1084 line, label, sign, tax-return line)
# sign: +1 add, -1 subtract. "income" lines carry their own sign (a loss is negative).
LINES = [
    ("w2", "wages", "1", "W-2 wages from the borrower's own business", +1,
     "W-2 box 5 (Medicare wages), employer EIN matching the business return"),
    ("schedule_b", "interest", "2a", "Interest from the borrower's own business", +1, "Schedule B, Part I"),
    ("schedule_b", "dividends", "2b", "Dividends from the borrower's own business", +1, "Schedule B, Part II"),

    ("schedule_c", "net_profit", "3a", "Net profit or (loss)", +1, "Schedule C line 31"),
    ("schedule_c", "nonrecurring_other_income", "3b", "Nonrecurring other income (subtract)", -1, "Schedule C line 6"),
    ("schedule_c", "nonrecurring_other_loss", "3b", "Nonrecurring other loss (add back)", +1, "Schedule C line 6"),
    ("schedule_c", "depletion", "3c", "Depletion", +1, "Schedule C line 12"),
    ("schedule_c", "depreciation", "3d", "Depreciation", +1, "Schedule C line 13"),
    ("schedule_c", "mileage_depreciation", "3d", "Vehicle depreciation in the standard mileage rate", +1,
     "Schedule C line 44a business miles x the year's depreciation rate"),
    ("schedule_c", "meals_excluded", "3e", "Non-deductible meals and entertainment (subtract)", -1,
     "Schedule C line 24b (the excluded portion)"),
    ("schedule_c", "business_use_of_home", "3f", "Business use of home", +1, "Schedule C line 30"),
    ("schedule_c", "amortization_casualty", "3g", "Amortization or casualty loss", +1,
     "Schedule C line 27a / Part V (other expenses)"),

    ("schedule_d", "recurring_capital_gains", "4a", "Recurring capital gains from the business", +1,
     "Schedule D (with the business returns showing they recur)"),

    ("schedule_e", "royalties", "5a", "Royalties received", +1, "Schedule E line 4"),
    ("schedule_e", "royalty_expenses", "5b", "Total expenses on royalties (subtract)", -1, "Schedule E line 20"),
    ("schedule_e", "royalty_depletion", "5c", "Depletion on royalties", +1, "Schedule E line 18"),

    ("schedule_f", "net_farm_profit", "6a", "Net farm profit or (loss)", +1, "Schedule F line 34"),
    ("schedule_f", "nontaxable_coop_ccc", "6b", "Non-taxable part of recurring co-op and CCC payments", +1,
     "Schedule F lines 3a less 3b, 5a less 5c (if likely to continue)"),
    ("schedule_f", "nonrecurring_other_income", "6c", "Nonrecurring other income (subtract)", -1, "Schedule F line 8"),
    ("schedule_f", "nonrecurring_other_loss", "6c", "Nonrecurring other loss (add back)", +1, "Schedule F line 8"),
    ("schedule_f", "depreciation", "6d", "Depreciation", +1, "Schedule F line 14"),
    ("schedule_f", "amortization_casualty_depletion", "6e", "Amortization, casualty loss or depletion", +1,
     "Schedule F line 32 (other expenses)"),
    ("schedule_f", "business_use_of_home", "6f", "Business use of home", +1, "Form 8829 / Schedule F other expenses"),

    ("k1_1065", "ordinary_income", "7a", "Ordinary income or (loss)", +1, "Schedule K-1 (Form 1065) box 1"),
    ("k1_1065", "net_rental", "7b", "Net rental real estate and other net rental income or (loss)", +1,
     "Schedule K-1 (Form 1065) boxes 2 and 3"),
    ("k1_1065", "guaranteed_payments", "7c", "Guaranteed payments to the partner", +1,
     "Schedule K-1 (Form 1065) box 4c (two-year history required)"),

    ("form_1065", "other_partnership_income", "8a", "Ordinary income from other partnerships (subtract)", -1,
     "Form 1065 line 4"),
    ("form_1065", "other_partnership_loss", "8a", "Ordinary loss from other partnerships (add back if it won't continue)", +1,
     "Form 1065 line 4"),
    ("form_1065", "nonrecurring_other_income", "8b", "Nonrecurring other income (subtract)", -1, "Form 1065 line 7"),
    ("form_1065", "nonrecurring_other_loss", "8b", "Nonrecurring other loss (add back)", +1, "Form 1065 line 7"),
    ("form_1065", "depreciation", "8c", "Depreciation", +1, "Form 1065 line 16c"),
    ("form_1065", "depreciation_8825", "8c", "Depreciation on rental real estate", +1, "Form 8825 line 14"),
    ("form_1065", "depletion", "8d", "Depletion", +1, "Form 1065 line 17"),
    ("form_1065", "amortization_casualty", "8e", "Amortization or casualty loss", +1, "Form 1065 line 21 statement"),
    ("form_1065", "notes_payable_lt1yr", "8f", "Mortgages and notes payable in less than 1 year (subtract)", -1,
     "Form 1065 Schedule L line 16, column (d)"),
    ("form_1065", "travel_entertainment_nondeductible", "8g", "Non-deductible travel and entertainment (subtract)", -1,
     "Form 1065 Schedule M-1 line 4b"),

    ("k1_1120s", "ordinary_income", "9a", "Ordinary income or (loss)", +1, "Schedule K-1 (Form 1120-S) box 1"),
    ("k1_1120s", "net_rental", "9b", "Net rental real estate and other net rental income or (loss)", +1,
     "Schedule K-1 (Form 1120-S) boxes 2 and 3"),

    ("form_1120s", "nonrecurring_other_income", "10a", "Nonrecurring other income (subtract)", -1, "Form 1120-S line 5"),
    ("form_1120s", "nonrecurring_other_loss", "10a", "Nonrecurring other loss (add back)", +1, "Form 1120-S line 5"),
    ("form_1120s", "depreciation", "10b", "Depreciation", +1, "Form 1120-S line 14"),
    ("form_1120s", "depreciation_8825", "10b", "Depreciation on rental real estate", +1, "Form 8825 line 14"),
    ("form_1120s", "depletion", "10c", "Depletion", +1, "Form 1120-S line 15"),
    ("form_1120s", "amortization_casualty", "10d", "Amortization or casualty loss", +1, "Form 1120-S line 20 statement"),
    ("form_1120s", "notes_payable_lt1yr", "10e", "Mortgages and notes payable in less than 1 year (subtract)", -1,
     "Form 1120-S Schedule L line 17, column (d)"),
    ("form_1120s", "travel_entertainment_nondeductible", "10f", "Non-deductible travel and entertainment (subtract)", -1,
     "Form 1120-S Schedule M-1 line 3b"),

    ("form_1120", "taxable_income", "11a", "Taxable income", +1, "Form 1120 line 30"),
    ("form_1120", "total_tax", "11b", "Total tax (subtract)", -1, "Form 1120 line 31"),
    ("form_1120", "nonrecurring_gains", "11c", "Nonrecurring gains (subtract)", -1, "Form 1120 lines 8 and 9"),
    ("form_1120", "nonrecurring_losses", "11c", "Nonrecurring losses (add back)", +1, "Form 1120 lines 8 and 9"),
    ("form_1120", "nonrecurring_other_income", "11d", "Nonrecurring other income (subtract)", -1, "Form 1120 line 10"),
    ("form_1120", "nonrecurring_other_loss", "11d", "Nonrecurring other loss (add back)", +1, "Form 1120 line 10"),
    ("form_1120", "depreciation", "11e", "Depreciation", +1, "Form 1120 line 20"),
    ("form_1120", "depletion", "11f", "Depletion", +1, "Form 1120 line 21"),
    ("form_1120", "amortization_casualty", "11g", "Amortization or casualty loss", +1, "Form 1120 line 26 statement"),
    ("form_1120", "nol_special_deductions", "11h", "Net operating loss and special deductions", +1, "Form 1120 line 29c"),
    ("form_1120", "notes_payable_lt1yr", "11i", "Mortgages and notes payable in less than 1 year (subtract)", -1,
     "Form 1120 Schedule L line 17, column (d)"),
    ("form_1120", "travel_entertainment_nondeductible", "11j", "Non-deductible travel and entertainment (subtract)", -1,
     "Form 1120 Schedule M-1 line 5c"),
    ("form_1120", "dividends_paid_to_borrower", "11l", "Dividends paid to the borrower (subtract)", -1,
     "Form 1040 Schedule B (avoids counting them twice)"),
]

# fields that describe a record rather than add to it
INFO_FIELDS = {"business", "year", "ownership_pct", "distributions", "business_miles", "meals_deductible",
               "standard_mileage", "guaranteed_payments_history", "ein_matches", "notes_roll_over",
               "current_assets", "inventory", "current_liabilities", "inventory_reliant", "note"}

FORMS = {
    "w2": "W-2 from own business", "schedule_b": "Schedule B", "schedule_c": "Schedule C", "schedule_d": "Schedule D",
    "schedule_e": "Schedule E royalties", "schedule_f": "Schedule F", "k1_1065": "Partnership K-1",
    "form_1065": "Form 1065", "k1_1120s": "S corporation K-1", "form_1120s": "Form 1120-S", "form_1120": "Form 1120",
}

# which source (income stream) each form belongs to, for the trend and the totals
SOURCE_KIND = {"w2": "W-2 wages", "schedule_b": "Schedule B", "schedule_c": "Schedule C", "schedule_d": "Schedule D",
               "schedule_e": "Royalties", "schedule_f": "Schedule F", "k1_1065": "Partnership", "form_1065": "Partnership",
               "k1_1120s": "S corporation", "form_1120s": "S corporation", "form_1120": "C corporation"}

# Form 1040 Schedule 1 lines that point to a schedule the analysis needs
SCHEDULE1 = {"schedule1_line3": ("business income or loss", ("schedule_c",), "Schedule C"),
             "schedule1_line5": ("rental real estate, royalties, partnerships, S corporations, trusts",
                                 ("k1_1065", "k1_1120s", "schedule_e"), "Schedule E with the K-1s"),
             "schedule1_line6": ("farm income or loss", ("schedule_f",), "Schedule F")}

# deductions that documentation can reverse: listed in the conditions
DOC_NOTES = (("nonrecurring_other_income", "of other income subtracted as nonrecurring: keep the evidence that it is "
              "one-time"),
             ("other_partnership_income", "of income from other partnerships subtracted: it can stay in only with "
              "documentation that it is recurring and available to the business"),
             ("notes_payable_lt1yr", "of notes payable in under a year subtracted: if they roll over regularly or "
              "liquid assets cover them, document it and rerun with notes_roll_over: yes"))
