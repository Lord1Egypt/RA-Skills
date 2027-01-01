---
name: carsxe
description: >
  Access the full suite of CarsXE vehicle data APIs — VIN decoding, license plate lookup,
  market value, vehicle history, safety recalls (VIN, year/make/model, batch, or campaign code), lien/theft checks,
  total cost of ownership, collateral scores for lenders, vehicle dimensions and classification,
  OBD-II diagnostic code decoding, vehicle images, international VIN decoding, Year/Make/Model
  lookups, YMM options, and plate/VIN OCR from images. Use this skill any
  time the user asks about a vehicle by VIN, plate, make/model, or OBD code. Also triggers for:
  "what's this car worth", "check for recalls", "any recalls on a 2023 Toyota Camry", "check recalls
  for this list of VINs", "what Toyota models were sold in 2023",
  "what does this car cost to own", "score this car as loan collateral", "will this truck fit",
  "what is recall code 37M2",
  "vehicle history report", "decode this plate", "what does check engine code X mean", or any
  automotive data query. Always use this skill when working with CarsXE APIs — do not guess API
  behavior without it.
version: 2.1.0
homepage: https://api.carsxe.com/docs
---

# CarsXE Skill

CarsXE provides a REST API for comprehensive vehicle data at `https://api.carsxe.com`.

Detailed parameter notes for newer endpoints live in `{baseDir}/references/`.

## API Key

The API key is injected as the `CARSXE_KEY` environment variable. Read it before
making any request:

- Use `process.env.CARSXE_KEY` in Node.js
- Use `$env:CARSXE_KEY` in PowerShell
- Use `$CARSXE_KEY` in bash/zsh

If `CARSXE_KEY` is empty or missing, tell the user to run:

```
openclaw config set skills.entries.carsxe.env.CARSXE_KEY "cxe_live_YOUR_KEY"
```

Then restart the gateway.

Always append `&source=openclaw` to every request.

---

## Quick API Map

| User intent                    | Endpoint                                      | Method | Key Parameters                                                                                             |
| ------------------------------ | --------------------------------------------- | ------ | ---------------------------------------------------------------------------------------------------------- |
| Decode a VIN / get specs       | `GET /specs`                                  | GET    | `vin`, optional: `deepdata`, `disableIntVINDecoding`                                                       |
| Decode a license plate         | `GET /v2/platedecoder`                        | GET    | `plate`, `country` (required), `state`, `district` (optional)                                              |
| Market value                   | `GET /v2/marketvalue`                         | GET    | `vin`, optional: `state`, `mileage`, `condition`                                                           |
| Vehicle history report         | `GET /history`                                | GET    | `vin`                                                                                                      |
| Vehicle images                 | `GET /images`                                 | GET    | `make`, `model`, optional: `year`, `trim`, `color`, `angle`, `photoType`, `size`, `license`, `transparent` |
| Safety recalls (VIN)           | `GET /v1/recalls`                             | GET    | `vin`                                                                                                      |
| Safety recalls (YMM)           | `GET /v1/recalls-ymm`                         | GET    | `year`, `make`, `model`                                                                                    |
| Safety recalls (batch)         | `POST /v1/recalls-batch/submit`               | POST   | JSON body: `vins` and/or `csv` / `csvUrl`; optional `webhookUrl`                                           |
| Safety recalls (batch)         | `GET /v1/recalls-batch/status\|results\|download` | GET | `batchId`                                                                                               |
| Lien & theft check             | `GET /v1/lien-theft`                          | GET    | `vin`                                                                                                      |
| International VIN              | `GET /v1/international-vin-decoder`           | GET    | `vin`                                                                                                      |
| Year/Make/Model lookup         | `GET /v1/ymm`                                 | GET    | `year`, `make`, `model`, optional: `trim`                                                                  |
| YMM options (dropdowns)        | `GET /v1/ymm-options`                         | GET    | optional: `dimension`, `year`, `make`, `model`, `trim`                                                     |
| OBD code diagnosis             | `GET /obdcodesdecoder`                        | GET    | `code`                                                                                                     |
| VIN OCR from image             | `POST /v1/vinocr`                             | POST   | JSON body: `{"image": "<URL>"}`                                                                            |
| Plate OCR from image           | `POST /platerecognition`                      | POST   | JSON body: `{"image": "<URL>"}`                                                                            |
| Recall campaign code           | `GET /v1/recalls-campaigns`                   | GET    | `make`, `code` (5 credits)                                                                                 |
| Recall campaign codes (bulk)   | `POST /v1/recalls-campaigns/bulk`             | POST   | JSON body: `make`, `codes` (5 credits per matched code)                                                    |
| Total cost of ownership        | `GET /v1/vehicle/tco`                         | GET    | `vin`, `zip`, `annual_miles`, optional: `years` (25 credits by default)                                    |
| Collateral score               | `POST /v1/vehicle/collateral-score`           | POST   | JSON body: `vin`, `mileage`, `zip`, optional: `loan_term_months`                                           |
| Collateral batch (submit)      | `POST /v1/vehicle/collateral-score/batch`     | POST   | JSON body: `vehicles`, optional: `webhook_url`                                                             |
| Collateral batch (status)      | `GET /v1/vehicle/collateral-score/batch`      | GET    | `batch_id`                                                                                                 |
| Vehicle dimensions             | `GET /v1/vehicle/dimensions`                  | GET    | `vin` (2 credits), or `plate` + `state` (7 credits), or `year` + `make` + `model` + `trim`                 |
| Classify vehicle from image    | `POST /v1/vehicle/classify`                   | POST   | JSON body: `{"upload_url": "<URL>"}` (9 credits)                                                           |
| Validate API key               | `GET /v1/auth/validate`                       | GET    | `key`                                                                                                      |

Credit costs above are the standard defaults. Managed or enterprise pricing can override them, so when you quote a cost, say that the user's plan may differ and point to https://carsxe.com/pricing.

Do **not** call `usPlateDecoder`.

<!-- VIN Watchlist is not on in production yet, so it is off by default and its endpoints are listed only in the reference file. Remove this gate when it is on. -->

VIN Watchlist is off by default. Only if the `CARSXE_ENABLE_WATCHLIST` environment variable is exactly `1`, read `{baseDir}/references/watchlist.md` and follow it. Otherwise do not call or offer it. If the user asks to monitor VINs, say it is not available yet.

---

## Workflow

### 1. Build the request URL

Replace `$CARSXE_KEY` with the actual value of the `CARSXE_KEY` environment variable.

### 2. Choose the right endpoint

- VIN provided → `/specs` first, chain to other endpoints as needed
- Plate provided → `/v2/platedecoder` to resolve VIN, then chain if needed
- Make/Model/Year only → `/v1/ymm` for specs, `/v1/ymm-options` for dropdowns / "what years was X sold", `/images` for photos
- Recalls by VIN → `/v1/recalls`; by year/make/model (no VIN) → `/v1/recalls-ymm`; many VINs / fleet / CSV → `/v1/recalls-batch/*`; manufacturer campaign code → `/v1/recalls-campaigns` (one) or `/v1/recalls-campaigns/bulk` (several)
- Cost to own / running costs → `/v1/vehicle/tco`; ask for `zip` and `annual_miles` if missing
- Loan collateral / LTV / risk tier → `/v1/vehicle/collateral-score`; ask for `mileage` and `zip` if missing; many vehicles → `/v1/vehicle/collateral-score/batch`
- Size / weight class / parking / towing → `/v1/vehicle/dimensions`; from a photo with a US plate → `POST /v1/vehicle/classify`
- OBD code (P/C/B/U + digits) → `/obdcodesdecoder`
- Image URL for VIN → `POST /v1/vinocr` with `{"image": "<URL>"}`
- Image URL for plate → `POST /platerecognition` with `{"image": "<URL>"}`

### 3. Chain requests when helpful

Example: *"Is this plate stolen and does it have open recalls?"*

1. `GET /v2/platedecoder` → extract VIN
2. In parallel: `GET /v1/lien-theft` + `GET /v1/recalls`

### 4. Present results

Format output clearly. Highlight important findings (open recalls, theft records, salvage titles) prominently.

---

## Error Handling

| HTTP Status         | Meaning                | Action                                                                              |
| ------------------- | ---------------------- | ----------------------------------------------------------------------------------- |
| 401 / `invalid key` | Bad or missing API key | Tell user to set key via `openclaw config set skills.entries.carsxe.env.CARSXE_KEY` |
| 402                 | Not enough credits     | Tell user, do not retry                                                             |
| 403                 | Not enabled            | Tell user this API is not enabled for their account                                 |
| 404 / `no results`  | VIN/plate not found    | Inform user, suggest double-checking                                                |
| 409 (recalls batch) | Batch still processing | Wait and re-check `/v1/recalls-batch/status`                                        |
| 409 (dimensions)    | Trim matches several   | Show `trim_options`, let the user pick one, retry with it                           |
| 409 (collateral)    | Another batch running  | Wait for it to finish before submitting again                                       |
| 429                 | Rate limit exceeded    | Wait and retry                                                                      |
| 5xx                 | Server error           | Retry once, then report error. Collateral score: see `references/collateral-score.md` |

Always check the `error` field in JSON responses — CarsXE sometimes returns HTTP 200 with an error body.

---

## Examples (replace $CARSXE_KEY with actual env var value)

**"What are the specs for VIN WBAFR7C57CC811956?"**
→ `GET https://api.carsxe.com/specs?key=$CARSXE_KEY&vin=WBAFR7C57CC811956&source=openclaw`

**"Decode California plate 7XER187"**
→ `GET https://api.carsxe.com/v2/platedecoder?key=$CARSXE_KEY&plate=7XER187&country=US&state=CA&source=openclaw`

**"What's my car worth? VIN WBAFR7C57CC811956, 45k miles, clean condition, California"**
→ `GET https://api.carsxe.com/v2/marketvalue?key=$CARSXE_KEY&vin=WBAFR7C57CC811956&state=CA&mileage=45000&condition=clean&source=openclaw`

**"Does this car have any recalls? 1C4JJXR64PW696340"**
→ `GET https://api.carsxe.com/v1/recalls?key=$CARSXE_KEY&vin=1C4JJXR64PW696340&source=openclaw`

**"Any recalls on a 2023 Toyota Camry?"**
→ `GET https://api.carsxe.com/v1/recalls-ymm?key=$CARSXE_KEY&year=2023&make=Toyota&model=Camry&source=openclaw`

**"Check recalls for this list of VINs"**
→ Submit: `POST https://api.carsxe.com/v1/recalls-batch/submit?key=$CARSXE_KEY&source=openclaw` with `Content-Type: application/json` and body `{"vins":["1HGBH41JXMN109186","5YJSA1E26HF000001"]}`
→ Status: `GET https://api.carsxe.com/v1/recalls-batch/status?key=$CARSXE_KEY&batchId=brb_mnablbn7_wvbaqv&source=openclaw`
→ Results: `GET https://api.carsxe.com/v1/recalls-batch/results?key=$CARSXE_KEY&batchId=brb_mnablbn7_wvbaqv&source=openclaw`
→ Download CSV: `GET https://api.carsxe.com/v1/recalls-batch/download?key=$CARSXE_KEY&batchId=brb_mnablbn7_wvbaqv&source=openclaw`

**"What is Volkswagen recall code 37M2?"**
→ `GET https://api.carsxe.com/v1/recalls-campaigns?key=$CARSXE_KEY&make=volkswagen&code=37M2&source=openclaw`

**"Look up Volkswagen recall codes 24TT and 37M2"**
→ `POST https://api.carsxe.com/v1/recalls-campaigns/bulk?key=$CARSXE_KEY&source=openclaw`
→ Body: `{"make":"volkswagen","codes":["24TT","37M2"]}`

**"What does VIN WBAFR7C57CC811956 cost to own for 5 years? ZIP 90210, 12k miles a year"**
→ `GET https://api.carsxe.com/v1/vehicle/tco?key=$CARSXE_KEY&vin=WBAFR7C57CC811956&zip=90210&annual_miles=12000&years=5&source=openclaw`

**"Score 3TMKB5FNXRM012539 as collateral: 42k miles, ZIP 20878, 48-month loan"**
→ `POST https://api.carsxe.com/v1/vehicle/collateral-score?key=$CARSXE_KEY&source=openclaw`
→ Body: `{"vin":"3TMKB5FNXRM012539","mileage":42000,"zip":"20878","loan_term_months":48}`

**"Score my loan book"**
→ Submit: `POST https://api.carsxe.com/v1/vehicle/collateral-score/batch?key=$CARSXE_KEY&source=openclaw` with `Content-Type: application/json` and body `{"vehicles":[{"vin":"3TMKB5FNXRM012539","mileage":42000,"zip":"20878"}]}`
→ Status and results: `GET https://api.carsxe.com/v1/vehicle/collateral-score/batch?key=$CARSXE_KEY&batch_id=8k2Yw1QeR4tTnVb7XcZa&source=openclaw`

**"How big is this car? WBAFR7C57CC811956"**
→ `GET https://api.carsxe.com/v1/vehicle/dimensions?key=$CARSXE_KEY&vin=WBAFR7C57CC811956&source=openclaw`

**"What kind of vehicle is in this photo: https://example.com/car.jpg"**
→ `POST https://api.carsxe.com/v1/vehicle/classify?key=$CARSXE_KEY&source=openclaw`
→ Body: `{"upload_url": "https://example.com/car.jpg"}`

**"What Toyota models were sold in 2023?"**
→ `GET https://api.carsxe.com/v1/ymm-options?key=$CARSXE_KEY&year=2023&make=Toyota&source=openclaw`

**"Check liens and theft for WBAFR7C57CC811956"**
→ `GET https://api.carsxe.com/v1/lien-theft?key=$CARSXE_KEY&vin=WBAFR7C57CC811956&source=openclaw`

**"Decode this international VIN: WF0MXXGBWM8R43240"**
→ `GET https://api.carsxe.com/v1/international-vin-decoder?key=$CARSXE_KEY&vin=WF0MXXGBWM8R43240&source=openclaw`

**"Look up 2020 Toyota Camry LE"**
→ `GET https://api.carsxe.com/v1/ymm?key=$CARSXE_KEY&year=2020&make=Toyota&model=Camry&trim=LE&source=openclaw`

**"My check engine light shows P0300"**
→ `GET https://api.carsxe.com/obdcodesdecoder?key=$CARSXE_KEY&code=P0300&source=openclaw`

**"Extract the VIN from this photo: https://user-images.githubusercontent.com/5663423/30922082-64edb4fa-a3a8-11e7-873e-3fbcdce8ea3a.png"**
→ `POST https://api.carsxe.com/v1/vinocr?key=$CARSXE_KEY&source=openclaw`
→ Body: `{"image": "https://user-images.githubusercontent.com/5663423/30922082-64edb4fa-a3a8-11e7-873e-3fbcdce8ea3a.png"}`

**"Extract the plate from this photo: https://imagedelivery.net/moyiiSImjJPI_EZVxNMBBw/f49aed53-d736-4370-f3f4-97418841c800/public"**
→ `POST https://api.carsxe.com/platerecognition?key=$CARSXE_KEY&source=openclaw`
→ Body: `{"image": "https://imagedelivery.net/moyiiSImjJPI_EZVxNMBBw/f49aed53-d736-4370-f3f4-97418841c800/public"}`

**"Get vehicle images for BMW X5 2019"**
→ `GET https://api.carsxe.com/images?key=$CARSXE_KEY&make=BMW&model=X5&year=2019&source=openclaw`
