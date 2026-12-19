# Router Auth, JWKS & Spoof-Proof Header Propagation

## 1. Anti-Spoofing Header Policy
- Never use wildcard header propagation (`matching: ".*"` or `matching: "(?i)^x-.*"`).
- Explicitly propagate only safe headers (e.g., `Accept-Language`, `X-Request-Id`, `traceparent`).
- Set trusted identity headers (`X-User-Id`, `X-Tenant-Id`) strictly via `op: set` from verified JWT claims so client-supplied headers are overwritten.

## 2. JWKS & Token Troubleshooting
1. Run `wg-skills auth test-token --token-env TEST_JWT --json` to verify `alg`, `kid`, `iss`, `aud`, and `scopes`.
2. Ensure the JWKS endpoint publishes signing keys with matching `kid` and valid `use: "sig"` metadata.
3. For custom error-flag response headers (e.g., `X-Has-Error` on HTTP 200 GraphQL errors), use router response header expressions referencing `request.error` (which captures both HTTP and GraphQL errors).
