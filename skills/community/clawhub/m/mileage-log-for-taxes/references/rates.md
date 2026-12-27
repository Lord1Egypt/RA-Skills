# Mileage rates on file (checked 22 December 2026)

## United States: IRS business standard mileage rate

| Trips on or after | Cents per mile | Source |
|---|---|---|
| 1 Jan 2022 | 58.5 | IRS announcement for 2022 |
| 1 Jul 2022 | 62.5 | IRS mid-year increase, 2022 |
| 1 Jan 2023 | 65.5 | IRS Notice 2023-03 |
| 1 Jan 2024 | 67 | IRS Notice 2024-08 |
| 1 Jan 2025 | 70 | IRS Notice 2025-05 |
| 1 Jan 2026 | 72.5 | IRS Notice 2026-10 (IR-2025-128) |
| 1 Jul 2026 | 76 | IRS Announcement 2026-11 (Internal Revenue Bulletin 2026-29) |

Medical and moving (armed forces) for 2026: 20.5c to 30 June, 23.5c from 1 July. Charity: 14c (set by law).
The skill applies the business rate only. Rates for 2027 are usually announced in late December; update
`IRS_BUSINESS` and `IRS_LATEST` in `scripts/mileage_log.py` when they are.

Rules that matter:
- The standard rate replaces actual vehicle costs (fuel, insurance, depreciation). Business parking and tolls can be
  added on top.
- To use the standard rate for a car you own, it must be chosen in the first year the car is used for business.
- Commuting from home to a regular place of work isn't deductible. Trips from a regular workplace to a client,
  or between work sites, are.
- Records: date, miles, destination and business purpose for each trip, made at or near the time (IRS Publication 463).

## United Kingdom: HMRC approved mileage allowance payments (AMAP)

| Vehicle | First 10,000 business miles in the tax year | Each mile over 10,000 |
|---|---|---|
| Cars and vans | 45p | 25p |
| Motorcycles | 24p | 24p |
| Bicycles | 20p | 20p |

Unchanged since 2011-12. The tax year runs 6 April to 5 April; the 10,000 miles reset each year. Employees paid
less than these amounts can claim the difference as Mileage Allowance Relief. Sole traders can use the same
simplified rates instead of actual costs for cars, vans and motorcycles (not for vehicles they've claimed capital
allowances on). Ordinary commuting to a permanent workplace isn't business travel.

These summaries are for orientation; check irs.gov or gov.uk before filing.
