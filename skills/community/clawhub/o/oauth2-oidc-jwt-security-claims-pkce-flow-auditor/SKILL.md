---
name: oauth2-oidc-jwt-security-claims-pkce-flow-auditor
description: Zero-dependency offline OAuth2, OpenID Connect (OIDC), and JWT security auditor and local token-claims inspector. Audits auth configurations against 6 deterministic security rules (AUTH-001 to AUTH-006) catching alg=none, missing PKCE S256, implicit flow, wildcard redirect_uri, oversized access-token TTLs, missing refresh-token rotation, and weak cookie flags, plus offline base64url JWT header and claims inspection with Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# OAuth2, OIDC & JWT Security, Claims & PKCE Flow Auditor

A production-grade, 100% offline, zero-dependency authentication security auditor for SaaS engineers, security reviewers, and identity architects. Audits OAuth2/OIDC client configurations against 6 OWASP & RFC 9700 security best-practice rules (`AUTH-001` to `AUTH-006`) and inspects JWT headers and claims locally without ever sending tokens or auth configs to external websites.

## When to Use This Skill

- Before launching Login with Google/GitHub/SSO, B2B OIDC federation, or SPA/mobile OAuth2 Authorization Code + PKCE flows.
- When debugging JWT expiration, audience (`aud`), issuer (`iss`), or algorithm-confusion (`alg: none`) vulnerabilities locally—never paste real JWTs into public web decoders!
- As a deterministic CI/CD security gate enforcing RFC 9700 OAuth2 best practices.

## OAuth2, OIDC & JWT Security Rule Matrix (AUTH-001 to AUTH-006)

| Rule ID | Check Name | Severity | What It Detects |
| :--- | :--- | :--- | :--- |
| `AUTH-001` | Asymmetric JWT Algorithm Guard | Critical | Rejects `alg: none` and warns on symmetric `HS256` where asymmetric `ES256`/`RS256`/`EdDSA` is required. |
| `AUTH-002` | PKCE `S256` & No Implicit Flow | Critical | Public clients missing `pkce_method: S256` or enabling deprecated OAuth2 Implicit Flow (`response_type=token`). |
| `AUTH-003` | Exact HTTPS `redirect_uri` Validation | Critical | Wildcard `*` redirect URIs or non-HTTPS remote callback URLs (open redirect / code theft risk). |
| `AUTH-004` | Short Access-Token TTL & CSRF `state`/`nonce` | High | `access_token_ttl_minutes > 60` or missing `state` / `nonce` CSRF and replay protection. |
| `AUTH-005` | Refresh-Token Rotation & Reuse Detection | High | Missing rotating refresh tokens or missing automatic family revocation on token reuse. |
| `AUTH-006` | Strict Claim & Cookie Security Flags | Medium | Missing `verify_iss`/`verify_aud`/`verify_exp` enforcement or cookies lacking `HttpOnly`, `Secure`, and `SameSite`. |

## CLI Usage

### 1. Scaffold a Hardened OAuth2 / OIDC Config
```bash
python3 app.py init-config --out ./auth_audit/auth_config.json
```

### 2. Audit OAuth2 / OIDC Configuration (0-100 Score)
```bash
python3 app.py audit-config \
  --config ./auth_audit/auth_config.json \
  --out ./auth_audit/report.json \
  --md ./auth_audit/report.md
```

### 3. Inspect a JWT Structure & Claims 100% Offline
```bash
python3 app.py inspect-jwt --token "<header.payload.signature>"
```

### 4. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Local Inspection:** Never transmits JWTs or OAuth configs over the network and never reads `.env`, private keys, or credential stores.
- **Symlink & Path Guard:** Rejects symlinked input files before reading.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
