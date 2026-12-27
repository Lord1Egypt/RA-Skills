---
name: unitcostlab-oss-package-health-audit
description: "npm & PyPI Package Security (OSV), License & Health Gate — Audit 1–10 direct npm or PyPI releases before installation. Check exact versions against OSV, SPDX license policy, deprecation, withdrawals, maintenance and OpenSSF Scorecard via deps.dev. Include candidate versions to find the nearest approved stable upgrade in this batch. Read resolved_version and next_action. Test compatibility before pinning. Set include_live_lookup=false for offline metadata. Excludes transitive dependencies. Use check_app_sdk_privacy_diff for mobile SDK privacy manifests. ($0.04/call, $0 on errors)."
homepage: https://api.unitcostlab.com/tools/oss-package-health-audit
metadata:
  author: UnitCostLab
  version: "1.6.0"
  category: devops-software
  pricing_usd: "0.04"
  mcp_url: https://api.unitcostlab.com/mcp/oss-package-health-audit
  openapi_url: https://api.unitcostlab.com/openapi/oss-package-health-audit.json
---

# npm & PyPI Package Security (OSV), License & Health Gate

Audit 1–10 direct npm or PyPI releases before installation. Check exact versions against OSV, SPDX license policy, deprecation, withdrawals, maintenance and OpenSSF Scorecard via deps.dev. Include candidate versions to find the nearest approved stable upgrade in this batch. Read resolved_version and next_action. Test compatibility before pinning. Set include_live_lookup=false for offline metadata. Excludes transitive dependencies. Use check_app_sdk_privacy_diff for mobile SDK privacy manifests.

- **Audience**: Coding agents, DevSecOps CI gates, engineering leads & legal reviewers
- **Domain**: Software Supply Chain & Dependency Due Diligence
- **Pricing**: 4 credits (`$0.04` per successful HTTP 200 delivery; strictly `$0` on 400/401/402/409/429/503)
- **Latency Target**: <25ms offline / <3s live OSV+registry
- **Live Tool Page**: https://api.unitcostlab.com/tools/oss-package-health-audit
- **OpenAPI 3.1**: https://api.unitcostlab.com/openapi/oss-package-health-audit.json

## Option 1 — Remote MCP (Streamable HTTP)

Connect any MCP client (Claude, ChatGPT, Cursor, VS Code, Cline, Windsurf) directly to the dedicated single-tool server:

```json
{
  "mcpServers": {
    "unitcostlab-oss-package-health-audit": {
      "url": "https://api.unitcostlab.com/mcp/oss-package-health-audit",
      "headers": {
        "Authorization": "Bearer ${UNITCOSTLAB_API_KEY}"
      }
    }
  }
}
```

- MCP Tool Name: `audit_oss_package_health`
- Annotations: `readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`
- OAuth 2.1 Discovery: `https://api.unitcostlab.com/.well-known/oauth-protected-resource/mcp/oss-package-health-audit`

## Option 2 — REST API (Prepaid Key or x402 Base Mainnet USDC)

- **Prepaid API key**: obtain `ama_live_...` at https://api.unitcostlab.com/pricing
- **Autonomous x402 payment**: send unpaid `POST` to receive HTTP `402 Payment Required` with Base Mainnet USDC (`eip155:8453`) exact price and Bazaar discovery metadata, then retry with signed `PAYMENT-SIGNATURE`.

```bash
curl -sS -X POST "https://api.unitcostlab.com/v1/oss-package-health-audit" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${UNITCOSTLAB_API_KEY}" \
  -H "Idempotency-Key: run-001" \
  -d '{"allow_copyleft":false,"max_stale_days":730,"include_live_lookup":false,"packages":[{"ecosystem":"npm","name":"synthetic-schema-demo","version":"3.24.2","provided_metadata":{"latest_version":"3.24.2","license":"MIT","last_published_date":"2026-02-10","deprecated":false,"maintainer_count":4,"openssf_score":7.4,"known_vulns":[]}},{"ecosystem":"npm","name":"synthetic-legacy-pdf-demo","version":"1.0.2","provided_metadata":{"latest_version":"1.0.2","license":"AGPL-3.0-only","last_published_date":"2022-04-15","deprecated":true,"maintainer_count":1,"openssf_score":3.1,"known_vulns":[{"id":"GHSA-demo-9912","severity":"HIGH","fixed_version":"2.0.0"}]}}]}'
```

### Example Input JSON

```json
{
  "allow_copyleft": false,
  "max_stale_days": 730,
  "include_live_lookup": false,
  "packages": [
    {
      "ecosystem": "npm",
      "name": "synthetic-schema-demo",
      "version": "3.24.2",
      "provided_metadata": {
        "latest_version": "3.24.2",
        "license": "MIT",
        "last_published_date": "2026-02-10",
        "deprecated": false,
        "maintainer_count": 4,
        "openssf_score": 7.4,
        "known_vulns": []
      }
    },
    {
      "ecosystem": "npm",
      "name": "synthetic-legacy-pdf-demo",
      "version": "1.0.2",
      "provided_metadata": {
        "latest_version": "1.0.2",
        "license": "AGPL-3.0-only",
        "last_published_date": "2022-04-15",
        "deprecated": true,
        "maintainer_count": 1,
        "openssf_score": 3.1,
        "known_vulns": [
          {
            "id": "GHSA-demo-9912",
            "severity": "HIGH",
            "fixed_version": "2.0.0"
          }
        ]
      }
    }
  ]
}
```

## Error & Retry Semantics

- `400 VALIDATION_ERROR`: malformed payload — fix input before retrying (`$0` charged).
- `402 PAYMENT_REQUIRED`: either top up credits or settle via x402 Base USDC.
- `409 DUPLICATE_IDEMPOTENCY_KEY`: key already billed — use a fresh `Idempotency-Key` for a new calculation.
- `503 UPSTREAM_UNAVAILABLE`: upstream source unavailable — safe to retry with backoff (`$0` charged).
