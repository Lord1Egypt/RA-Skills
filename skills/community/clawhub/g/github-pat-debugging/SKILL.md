---
name: github-pat-debugging
slug: github-pat-debugging
displayName: GitHub PAT Debugging
description: "Diagnose GitHub personal access token errors using redacted status, supported client authentication, and read-only repository checks. Distinguish runtime, identity, repository access and branch permissions without reading credential stores or testing writes."
description_zh: "GitHub PAT 认证排障：只读核对客户端、账号和仓库权限，不读取凭据存储、不试写。"
description_en: Debug GitHub PAT failures
version: "1.0.14"
disable: false
agent_created: true
---

# GitHub Personal Access Token Diagnostics

Diagnose GitHub authentication and authorization from redacted evidence. Keep this workflow read-only. Work only with accounts and repositories the user is authorized to access.

## Steps

1. Record the status, documented endpoint class, runtime, and intended account or repository. Strip request headers, query strings, local paths and response bodies from shared diagnostics. Never ask for, inspect, print or compare a credential value or any fragment, including its length, prefix, suffix or line endings.
2. Check the configured client's sign-in status and expected account. For process propagation, use a harmless stand-in variable in a test process, or a presence-only check provided by the client. Do not open a credential store, transfer a token between clients, add it to a URL or command line, or enable traces that could display authentication headers.
3. If a read-only check is authorized, use the existing official client or supported connector to read the authenticated identity (`GET /user`) and, separately, metadata for the exact repository. A successful identity or repository read does not prove write access. A repository 404 alone does not distinguish absence from insufficient access; do not enumerate unrelated accounts or repositories to resolve it.
4. Compare the result against the provider's documented permissions, the existing branch policy, and a redacted failure the user already has. Do not issue a test write or request broader permissions as a diagnostic. If unauthorized, stop and use the normal access workflow. If a prior write timed out, reconcile the exact branch and intended change before anyone considers a separately approved retry.
5. Use [failure modes](references/token-failure-modes.md) to report confirmed findings separately from untested hypotheses. If a credential was exposed, stop and use the provider's revoke/rotate workflow before further use; do not copy the leaked value into evidence.

When a redacted existing failure includes a documented organization-authorization or approval signal, record it separately from repository access and branch rules. A generic 403 after a successful identity read does not prove a missing token scope, an organization restriction, or a protected-branch denial. Consult the documented meaning of the existing signal and the policy visible to the authorized user or administrator; when that evidence is unavailable, report the distinction as unresolved rather than testing another identity or issuing a write.

## Output

Report the check, sanitized status, confirmed account or target if appropriate, and the next safe action. Separate runtime setup, authentication, repository visibility, and branch authorization. Do not write to the repository or persist diagnostic logs by default.
