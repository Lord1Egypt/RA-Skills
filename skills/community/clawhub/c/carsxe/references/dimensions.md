# Dimensions and Classify

Vehicle size, weight class, parking category, fuel economy, towing, and payload. Use Dimensions for a VIN, US plate, or year/make/model/trim. Use Classify for a photo.

## Dimensions

```
GET https://api.carsxe.com/v1/vehicle/dimensions?key=$CARSXE_KEY&vin={VIN}&source=openclaw
GET https://api.carsxe.com/v1/vehicle/dimensions?key=$CARSXE_KEY&plate={PLATE}&state={STATE}&source=openclaw
GET https://api.carsxe.com/v1/vehicle/dimensions?key=$CARSXE_KEY&year={YEAR}&make={MAKE}&model={MODEL}&trim={TRIM}&source=openclaw
```

Send exactly **one** of these inputs. Mixing them returns HTTP 400.

| Input | Parameters | Cost |
| --- | --- | --- |
| VIN | `vin` | 2 credits |
| US plate | `plate`, `state` | 7 credits |
| Year/make/model/trim | `year`, `make`, `model`, `trim` (all required) | Billed as a YMM lookup |

These are the default costs. Managed or enterprise pricing can override them.

If you already have the VIN, use it instead of the plate.

HTTP 409 means the trim matches several styles. Show `trim_options`, let the user pick one, then retry with that exact name. Only a 200 is billed.

## Classify

```
POST https://api.carsxe.com/v1/vehicle/classify?key=$CARSXE_KEY&source=openclaw
Content-Type: application/json
{"upload_url":"https://..."}
```

Costs 9 credits by default. Managed or enterprise pricing can override this. See https://carsxe.com/pricing.

The body field is `upload_url`, not `image` as in VIN and plate OCR. It must be a public HTTP or HTTPS image URL that shows exactly one readable US plate. The plate is read and decoded to a VIN, so a photo without a plate cannot be classified: HTTP 422, not billed.

## Present

Both return the same shape:

- `vehicle`: year, make, model, trim
- `dimensions`: inches, pounds, and cubic feet
- `classification`: `body_style`, `parking_category`, `weight_class`, `is_commercial`, `passenger_capacity`
- `fuel_and_energy` and `towing_and_hauling`

`null` or `unknown` means the value is not known. Do not fill it in.
