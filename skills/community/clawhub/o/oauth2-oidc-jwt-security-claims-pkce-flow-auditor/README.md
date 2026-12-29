# OAuth2, OIDC & JWT Security, Claims & PKCE Flow Auditor

A zero-dependency, 100% offline authentication security auditor and local JWT claims inspector. Validate RFC 9700 OAuth2/OIDC best practices (`AUTH-001` to `AUTH-006`)—catching `alg: none`, missing PKCE `S256`, implicit flow, wildcard redirect URIs, oversized token TTLs, missing refresh-token rotation, and insecure cookies—without ever pasting sensitive tokens into external websites.

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Scaffold a hardened OAuth2/OIDC config
python3 app.py init-config --out ./auth_audit/auth_config.json

# 3. Audit auth config & export Markdown report
python3 app.py audit-config --config ./auth_audit/auth_config.json --md ./auth_audit/report.md
```
