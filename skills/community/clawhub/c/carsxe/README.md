# CarsXE Skill for OpenClaw

Access the full suite of [CarsXE](https://api.carsxe.com) vehicle data APIs from [OpenClaw](https://openclaw.ai) — decode VINs, look up license plates, get market values, check history, recalls (VIN, YMM, batch, or campaign code), YMM options, liens, total cost of ownership, collateral scores, dimensions, OBD codes, and more.

Published on ClawHub as [@carsxe/carsxe](https://clawhub.ai/carsxe/carsxe).

## Features

| Intent | Endpoint |
| --- | --- |
| Decode a VIN / specs | `GET /specs` |
| License plate lookup | `GET /v2/platedecoder` |
| Market value | `GET /v2/marketvalue` |
| Vehicle history | `GET /history` |
| Vehicle images | `GET /images` |
| Safety recalls (VIN) | `GET /v1/recalls` |
| Safety recalls (year/make/model) | `GET /v1/recalls-ymm` |
| Safety recalls (batch) | `POST/GET /v1/recalls-batch/*` |
| Recall campaign codes | `GET /v1/recalls-campaigns`, `POST /v1/recalls-campaigns/bulk` |
| Total cost of ownership | `GET /v1/vehicle/tco` |
| Collateral score | `POST /v1/vehicle/collateral-score` |
| Collateral score (batch) | `POST/GET /v1/vehicle/collateral-score/batch` |
| Vehicle dimensions | `GET /v1/vehicle/dimensions` |
| Classify vehicle from a photo | `POST /v1/vehicle/classify` |
| Lien & theft | `GET /v1/lien-theft` |
| International VIN | `GET /v1/international-vin-decoder` |
| Year/Make/Model specs | `GET /v1/ymm` |
| YMM options (dropdowns) | `GET /v1/ymm-options` |
| OBD-II decoder | `GET /obdcodesdecoder` |
| VIN OCR | `POST /v1/vinocr` |
| Plate OCR | `POST /platerecognition` |

The skill is auto-invoked from natural language. Agents call `https://api.carsxe.com` with `key=$CARSXE_KEY` and `source=openclaw` on every request.

## Credit costs

These are the standard default costs. Managed or enterprise pricing can override them, so your plan may differ.

| Endpoint | Default credits |
| --- | --- |
| Total cost of ownership | 25 |
| Classify | 9 |
| Dimensions | 2 for a VIN, 7 for a US plate |
| Recall campaign | 5 |
| Recall campaigns (bulk) | 5 per matched code |

See [pricing](https://carsxe.com/pricing) for current prices and the other endpoints.

## Installation

```bash
openclaw skills install carsxe
```

Or from ClawHub:

```bash
openclaw skills install @carsxe/carsxe
```

## Setup

Get an API key from the [CarsXE developer dashboard](https://api.carsxe.com/dashboard/developer), then:

```bash
openclaw config set skills.entries.carsxe.env.CARSXE_KEY "cxe_live_YOUR_KEY"
```

Restart the OpenClaw gateway after setting the key.

## Usage examples

Just describe what you need — OpenClaw selects the endpoint and chains calls when required.

- *"What are the specs for VIN WBAFR7C57CC811956?"* → `/specs`
- *"Decode California plate 7XER187"* → `/v2/platedecoder`
- *"What's this car worth?"* → `/v2/marketvalue`
- *"Does this VIN have any recalls?"* → `/v1/recalls`
- *"Any recalls on a 2023 Toyota Camry?"* → `/v1/recalls-ymm`
- *"Check recalls for this list of VINs"* → `/v1/recalls-batch/*`
- *"What is Volkswagen recall code 37M2?"* → `/v1/recalls-campaigns`
- *"What does this car cost to own for 5 years?"* → `/v1/vehicle/tco`
- *"Score this car as loan collateral"* → `/v1/vehicle/collateral-score`
- *"How big is this truck?"* → `/v1/vehicle/dimensions`
- *"What kind of vehicle is in this photo?"* → `/v1/vehicle/classify`
- *"What Toyota models were sold in 2023?"* → `/v1/ymm-options`
- *"Check liens and theft for this VIN"* → `/v1/lien-theft`
- *"My check engine light shows P0300"* → `/obdcodesdecoder`

## Skill layout

```
SKILL.md                      # Agent instructions + API map
references/api-reference.md   # Full endpoint table
references/recalls-ymm.md
references/recalls-batch.md
references/recalls-campaigns.md
references/ymm-options.md
references/tco.md
references/collateral-score.md
references/dimensions.md
```

## Docs

- Skill listing: [clawhub.ai/carsxe/carsxe](https://clawhub.ai/carsxe/carsxe)
- API docs: [api.carsxe.com/docs](https://api.carsxe.com/docs)
- OpenClaw install guide: [api.carsxe.com/docs/integrations/openclaw-quickstart](https://api.carsxe.com/docs/integrations/openclaw-quickstart)

## License

MIT © CarsXE
