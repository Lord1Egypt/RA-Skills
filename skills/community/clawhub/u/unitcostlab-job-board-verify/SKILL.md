---
name: unitcostlab-job-board-verify
description: "Job Listing Official ATS & Remote Geo-Limit Verifier — Check a job against Greenhouse, Lever, Ashby, SmartRecruiters, JobPosting JSON-LD or an official snapshot. Resolve posting IDs, competing titles and deadlines. Compare applicant work country or US state with official remote, hybrid, authorization and timezone limits. Returns decision.action, match basis, geographic fit and a public application link when available. Verify employer ownership of the supplied board separately. Partial sources cannot prove absence. For US pay-disclosure rules use check_us_job_posting_compliance. ($0.06/call, $0 on errors)."
homepage: https://api.unitcostlab.com/tools/job-board-verify
metadata:
  author: UnitCostLab
  version: "1.6.0"
  category: compliance-legal
  pricing_usd: "0.06"
  mcp_url: https://api.unitcostlab.com/mcp/job-board-verify
  openapi_url: https://api.unitcostlab.com/openapi/job-board-verify.json
---

# Job Listing Official ATS & Remote Geo-Limit Verifier

Check a job against Greenhouse, Lever, Ashby, SmartRecruiters, JobPosting JSON-LD or an official snapshot. Resolve posting IDs, competing titles and deadlines. Compare applicant work country or US state with official remote, hybrid, authorization and timezone limits. Returns decision.action, match basis, geographic fit and a public application link when available. Verify employer ownership of the supplied board separately. Partial sources cannot prove absence. For US pay-disclosure rules use check_us_job_posting_compliance.

- **Audience**: Job aggregators, career agents, recruiting ops & market researchers
- **Domain**: Recruiting Verification & Remote Eligibility
- **Pricing**: 6 credits (`$0.06` per successful HTTP 200 delivery; strictly `$0` on 400/401/402/409/429/503)
- **Latency Target**: <25ms offline / <4s live Greenhouse/Lever/Ashby
- **Live Tool Page**: https://api.unitcostlab.com/tools/job-board-verify
- **OpenAPI 3.1**: https://api.unitcostlab.com/openapi/job-board-verify.json

## Option 1 — Remote MCP (Streamable HTTP)

Connect any MCP client (Claude, ChatGPT, Cursor, VS Code, Cline, Windsurf) directly to the dedicated single-tool server:

```json
{
  "mcpServers": {
    "unitcostlab-job-board-verify": {
      "url": "https://api.unitcostlab.com/mcp/job-board-verify",
      "headers": {
        "Authorization": "Bearer ${UNITCOSTLAB_API_KEY}"
      }
    }
  }
}
```

- MCP Tool Name: `verify_job_board_listing`
- Annotations: `readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`
- OAuth 2.1 Discovery: `https://api.unitcostlab.com/.well-known/oauth-protected-resource/mcp/job-board-verify`

## Option 2 — REST API (Prepaid Key or x402 Base Mainnet USDC)

- **Prepaid API key**: obtain `ama_live_...` at https://api.unitcostlab.com/pricing
- **Autonomous x402 payment**: send unpaid `POST` to receive HTTP `402 Payment Required` with Base Mainnet USDC (`eip155:8453`) exact price and Bazaar discovery metadata, then retry with signed `PAYMENT-SIGNATURE`.

```bash
curl -sS -X POST "https://api.unitcostlab.com/v1/job-board-verify" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${UNITCOSTLAB_API_KEY}" \
  -H "Idempotency-Key: run-001" \
  -d '{"as_of_date":"2026-12-19","company_name":"Northstar Data Systems","claimed_title":"Senior Backend Engineer","claimed_job_id":"gh-78412","applicant_us_state":"CO","claimed_location":"Remote (Worldwide)","claimed_remote_scope":"remote_worldwide","official_board_complete":true,"official_jobs_snapshot":[{"job_id":"gh-78412","title":"Senior Backend Engineer","location":"Remote - US Only (CA, WA, NY)","apply_url":"https://boards.greenhouse.io/northstardata/jobs/78412","description_text":"This role is remote within the United States only (eligible states: CA, WA, NY; excluding CO). Candidates must hold active US work authorization and overlap EST/PST core hours.","updated_at":"2026-12-15"},{"job_id":"gh-78490","title":"Product Designer","location":"Hybrid - Austin, TX (3 days/week)","apply_url":"https://boards.greenhouse.io/northstardata/jobs/78490","updated_at":"2026-12-12"}]}'
```

### Example Input JSON

```json
{
  "as_of_date": "2026-12-19",
  "company_name": "Northstar Data Systems",
  "claimed_title": "Senior Backend Engineer",
  "claimed_job_id": "gh-78412",
  "applicant_us_state": "CO",
  "claimed_location": "Remote (Worldwide)",
  "claimed_remote_scope": "remote_worldwide",
  "official_board_complete": true,
  "official_jobs_snapshot": [
    {
      "job_id": "gh-78412",
      "title": "Senior Backend Engineer",
      "location": "Remote - US Only (CA, WA, NY)",
      "apply_url": "https://boards.greenhouse.io/northstardata/jobs/78412",
      "description_text": "This role is remote within the United States only (eligible states: CA, WA, NY; excluding CO). Candidates must hold active US work authorization and overlap EST/PST core hours.",
      "updated_at": "2026-12-15"
    },
    {
      "job_id": "gh-78490",
      "title": "Product Designer",
      "location": "Hybrid - Austin, TX (3 days/week)",
      "apply_url": "https://boards.greenhouse.io/northstardata/jobs/78490",
      "updated_at": "2026-12-12"
    }
  ]
}
```

## Error & Retry Semantics

- `400 VALIDATION_ERROR`: malformed payload — fix input before retrying (`$0` charged).
- `402 PAYMENT_REQUIRED`: either top up credits or settle via x402 Base USDC.
- `409 DUPLICATE_IDEMPOTENCY_KEY`: key already billed — use a fresh `Idempotency-Key` for a new calculation.
- `503 UPSTREAM_UNAVAILABLE`: upstream source unavailable — safe to retry with backoff (`$0` charged).
