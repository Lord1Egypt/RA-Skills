# Total Cost of Ownership (TCO)

Projected cost to own one vehicle: depreciation, energy, insurance, maintenance, and registration. US ZIP codes only.

```
GET https://api.carsxe.com/v1/vehicle/tco?key=$CARSXE_KEY&vin={VIN}&zip={ZIP}&annual_miles={ANNUAL_MILES}&source=openclaw[&years={YEARS}]
```

Costs 25 credits by default. Managed or enterprise pricing can override this. See https://carsxe.com/pricing.

## Parameters

| Name | Required | Notes |
| --- | --- | --- |
| `vin` | yes | 17 characters |
| `zip` | yes | 5-digit US ZIP code |
| `annual_miles` | yes | Whole number, 0 to 1,000,000 |
| `years` | no | Whole number, 1 to 30. Default 5 |

Ask for `zip` and `annual_miles` if the user did not give them. Do not guess.

## Present

- `tco_summary`: `total_cost`, `monthly_average`, `cost_per_mile`, `years`, and `interpretation`
- `cost_breakdown` by category
- `ev_comparison` when it is not `null`: `delta_vs_input` is the EV total minus this vehicle's total

Costs are projections in constant US dollars, not quotes. HTTP 422 means the vehicle has too little data for a projection. It is not billed.
