# CarsXE API reference (OpenClaw)

**Base URL:** `https://api.carsxe.com`

Append `key=$CARSXE_KEY` and `source=openclaw` on **every** request.

Do **not** call `usPlateDecoder`.

| Intent | Endpoint | Method | Parameters |
| --- | --- | --- | --- |
| VIN specs | `/specs` | GET | `vin`; optional `deepdata`, `disableIntVINDecoding` |
| Plate decoder | `/v2/platedecoder` | GET | `plate`, `country` (required); optional `state`, `district` |
| Market value | `/v2/marketvalue` | GET | `vin`; optional `state`, `mileage`, `condition` |
| History | `/history` | GET | `vin` |
| Images | `/images` | GET | `make`, `model`; optional `year`, `trim`, `color`, `angle`, `photoType`, `size`, `license`, `transparent` |
| Recalls (VIN) | `/v1/recalls` | GET | `vin` |
| Recalls (YMM) | `/v1/recalls-ymm` | GET | `year`, `make`, `model` |
| Recalls batch submit | `/v1/recalls-batch/submit` | POST | JSON `vins` and/or `csv` / `csvUrl`; optional `webhookUrl` |
| Recalls batch status | `/v1/recalls-batch/status` | GET | `batchId` |
| Recalls batch results | `/v1/recalls-batch/results` | GET | `batchId` |
| Recalls batch download | `/v1/recalls-batch/download` | GET | `batchId` (returns `text/csv`) |
| Recall campaign | `/v1/recalls-campaigns` | GET | `make`, `code` |
| Recall campaigns bulk | `/v1/recalls-campaigns/bulk` | POST | JSON `make`, `codes` (1 to 100) |
| Total cost of ownership | `/v1/vehicle/tco` | GET | `vin`, `zip`, `annual_miles`; optional `years` |
| Collateral score | `/v1/vehicle/collateral-score` | POST | JSON `vin`, `mileage`, `zip`; optional `loan_term_months` |
| Collateral score batch submit | `/v1/vehicle/collateral-score/batch` | POST | JSON `vehicles` (1 to 500); optional `webhook_url` |
| Collateral score batch status | `/v1/vehicle/collateral-score/batch` | GET | `batch_id` |
| Dimensions | `/v1/vehicle/dimensions` | GET | one of: `vin`; `plate`, `state`; `year`, `make`, `model`, `trim` |
| Classify | `/v1/vehicle/classify` | POST | JSON `{"upload_url": "<URL>"}` |
| Lien & theft | `/v1/lien-theft` | GET | `vin` |
| International VIN | `/v1/international-vin-decoder` | GET | `vin` |
| YMM specs | `/v1/ymm` | GET | `year`, `make`, `model`; optional `trim` |
| YMM options | `/v1/ymm-options` | GET | optional `dimension`, `year`, `make`, `model`, `trim` |
| OBD decoder | `/obdcodesdecoder` | GET | `code` |
| VIN OCR | `/v1/vinocr` | POST | JSON `{"image": "<URL>"}` |
| Plate OCR | `/platerecognition` | POST | JSON `{"image": "<URL>"}` |
| Auth validate | `/v1/auth/validate` | GET | `key` |

## Routing

- Recalls: VIN → `/v1/recalls`; year/make/model → `/v1/recalls-ymm`; many VINs → `/v1/recalls-batch/*`; manufacturer campaign code → `/v1/recalls-campaigns`
- YMM: dropdowns / "what years was X sold" → `/v1/ymm-options`; full specs → `/v1/ymm`
- Collateral: one vehicle → `/v1/vehicle/collateral-score`; many → `/v1/vehicle/collateral-score/batch`
- Size and weight class: VIN, US plate, or YMM + trim → `/v1/vehicle/dimensions`; photo → `/v1/vehicle/classify`

## Details

- [Recalls by YMM](recalls-ymm.md)
- [Recalls Batch](recalls-batch.md)
- [Recall Campaigns](recalls-campaigns.md)
- [YMM Options](ymm-options.md)
- [Total Cost of Ownership](tco.md)
- [Collateral Score](collateral-score.md)
- [Dimensions and Classify](dimensions.md)
