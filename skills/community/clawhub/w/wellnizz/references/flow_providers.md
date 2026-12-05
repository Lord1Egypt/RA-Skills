# Find providers

Guide: `https://docs.wellnizz.com/use-cases/find-providers`.

1. `GET /providers` returns genome kits, nearby lab draws, and wearables grouped by modality. Filter with `?modality=genetics&type=wgs`, or add `?modality=biomarkers&postal_code=...&radius_miles=...` for bookable draw sites.
2. Once the user orders a kit, books a draw, or picks a device, continue with the upload and analysis for whatever they chose. MCP exposes the same catalog as `find_providers` and `find_nearby_labs`. Those tools take a city, country, or region. Do not send a postal code, GPS coordinates, or a street address. The REST provider search can still take `postal_code`.

Use this flow when the user has no data yet, or when [Connect data](flow_connect.md) finds a modality this deployment cannot ingest. After they have a file or a connected device, return to the outcome they originally asked for.
