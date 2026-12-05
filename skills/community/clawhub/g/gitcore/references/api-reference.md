# GitCore REST & MCP Quick Reference

Base URL: `https://gitcore.net` (override via `GITCORE_URL` for Dedicated Sovereign VPC / Air-Gapped deployments)
Auth Header: `Authorization: Bearer gitcore_pat_<token>`

## Endpoints Summary

| MCP Tool | HTTP Method & Path | Key Fields |
| :--- | :--- | :--- |
| `create_repo` | `POST /api/repos` | `name`, `owner?`, `description?`, `defaultBranch?`, `isPrivate?`, `initReadme?` |
| `push_stacked_pr` | `POST /api/repos/:owner/:repo/pulls/stacked` | `head`, `title`, `base?`, `parentPrNumber?`, `body?`, `files?[]`, `attestation?` |
| `enqueue_speculative_merge` | `POST /api/repos/:owner/:repo/pulls/:number/queue` | `mergeStrategy?` (`merge\|squash\|rebase`), `commitTitle?`, `autoProcess?` |
| `get_sarif_review` | `GET /api/repos/:owner/:repo/pulls/:number/reviews/sarif` | Returns `sarifLog`, `findings[]`, `reviewsSummary`, `autoApprovalStatus` |
| `sign_agent_attestation` | `POST /api/repos/:owner/:repo/pulls/:number/attestation` | `agentId`, `model`, `runId?`, `promptHash?`, `confidenceScore?`, `clientSignature?` |
| `submit_sarif_review` | `POST /api/repos/:owner/:repo/pulls/:number/reviews/sarif` | `sarif` (OASIS SARIF v2.1.0 object) |
| `get_pull_request_stack` | `GET /api/repos/:owner/:repo/pulls/:number/stack` | Returns `ancestors[]`, `descendants[]`, `canMerge`, `blockers[]` |
| `search_public_repos` | `GET /api/explore?q=...` | Optional `query`; returns matching public repositories |

The MCP server also exposes these read-only resources:

| MCP Resource | Content |
| :--- | :--- |
| `gitcore://llms.txt` | Concise capability and integration index |
| `gitcore://llms-full.txt` | Full agent-oriented technical reference |
| `gitcore://openapi.json` | OpenAPI 3.1 API contract |

## Related REST-Only Endpoints

These endpoints are part of GitCore's REST API but are not MCP tools:

| Operation | HTTP Method & Path | Key Fields |
| :--- | :--- | :--- |
| Rebase a pull request | `POST /api/repos/:owner/:repo/pulls/:number/rebase` | `targetBase?` |
