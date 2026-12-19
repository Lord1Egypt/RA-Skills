# CLI, Container & Auth/RBAC Failure Triage

## 1. Isolating 403 / Permission Failures
1. Confirm credentials come from the intended org/namespace (`wg-skills auth status --json`).
2. Decode JWT claims offline (`wg-skills auth test-token --token-env MY_JWT --json`) to check `iss`, `aud`, `exp`, and `scopeFormat` (`space-delimited-string` vs. `array(scp)`).
3. If credentials and RBAC roles are valid but CI still gets `403`, check for an upstream WAF blocking request payloads or user agents.

## 2. Read-Only Containers & Version Skew
- **Read-only `$HOME`:** In non-root CI containers, ensure cache dirs redirect to `$TMPDIR` (`npm_config_cache="$TMPDIR/wg-npm-cache"`) or use the standalone Go `wg-skills` binary which gracefully degrades on read-only `$HOME`.
- **Protobuf decode errors / crashes after upgrades:** Indicates CLI version drift relative to the control plane; pin a compatible CLI release via `wg-skills upgrade --json`.
