# MCP Tool Curation, OAuth 2.1 & Agent Isolation

## 1. Per-Agent Isolation Patterns
- **Read-Scale & Blast-Radius Isolation:** Run a dedicated read-only Cosmo Router deployment (backed by a filtered contract and mutation-blocked MCP operations) for autonomous agent traffic so agent bursts cannot impact core user traffic.
- **Auditability:** Enable router access logs tagging MCP-originated calls, operation names, and caller principals so security teams can audit every agent action.

## 2. OAuth 2.1 & Multi-Scope Token Checklist
1. Confirm target Cosmo Router version is `>= 0.308.0`.
2. Pass user bearer tokens through from the agent harness rather than sharing a single over-privileged service token across users.
3. Inspect test JWTs with `wg-skills auth test-token --token-env MCP_TEST_JWT --json` to verify whether your IdP emits space-delimited `scope` strings or `scp` arrays, and test multi-scope tokens before production rollout.
