---
name: openapi-spec-guard
description: Local OpenAPI 3.x / Swagger linter and breaking-change detector — checks auth security schemes, 4xx/5xx error responses, HTTPS servers, operationIds, and v1-vs-v2 removed routes offline.
---

# OpenAPI-Spec Guard — REST API & Breaking-Change Auditor

Prevent broken client SDKs and undocumented endpoints before shipping API updates. **OpenAPI-Spec Guard** lints OpenAPI JSON specs offline and detects breaking route removals between versions.

## When to Use This Skill

Activate this skill whenever the user wants to:
- Lint a FastAPI, Express, or Swagger `openapi.json` spec (`0–100 API Contract Score`).
- Compare a new API spec against a previous release (`--compare-old`) to catch breaking route/method removals before deployment.

---

## Step 1: Run the Deterministic OpenAPI Auditor

```bash
python scripts/openapi_audit.py --spec ./openapi.json
```

For breaking-change comparison:

```bash
python scripts/openapi_audit.py --spec ./openapi-v2.json --compare-old ./openapi-v1.json
```

---

## Step 2: Fix Contract Gaps & Re-Verify

1. Resolve `CRITICAL` (`API-005` breaking changes → deprecate or bump `/v2/`).
2. Add `securitySchemes`, `4xx/5xx` error schemas, `operationId`, and HTTPS server URLs.
3. Re-run `openapi_audit.py` to confirm `API_CONTRACT_READY` (`>= 85/100`).
