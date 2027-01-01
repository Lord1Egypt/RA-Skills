# Recall Campaigns

Look up a manufacturer recall campaign code (for example Volkswagen `37M2`) and get the campaign behind it. No VIN required. Exact match on make and code.

The costs below are the defaults. Managed or enterprise pricing can override them.

## One code

```
GET https://api.carsxe.com/v1/recalls-campaigns?key=$CARSXE_KEY&make={MAKE}&code={CODE}&source=openclaw
```

Costs 5 credits by default. `make` and `code` are both required. HTTP 404 means no campaign matches. It is not billed.

Present from `data`: `campaign_code`, `recall_class`, `description`, `nhtsa_campaign_number`, `component`, `models`, `model_years`, `confidence`. An empty string means not recorded.

## Bulk

1 to 100 codes for **one** make. For several makes, send one request per make.

```
POST https://api.carsxe.com/v1/recalls-campaigns/bulk?key=$CARSXE_KEY&source=openclaw
Content-Type: application/json
{"make":"volkswagen","codes":["24TT","37M2"]}
```

Costs 5 credits per matched code by default. Unmatched and duplicate codes are not billed.

Present `matched` and `unmatched` separately. HTTP 200 with an empty `matched` list means that no code was found.

A campaign describes a group of vehicles, not one vehicle. To check a specific vehicle, use `/v1/recalls` with its VIN.
