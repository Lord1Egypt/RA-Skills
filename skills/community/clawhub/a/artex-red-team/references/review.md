# Deployment review checklist

Source: Joas A Santos, ARTEX Complete Manual v2.2, December 2026, 77 pages. Verify against installed version. Independent summary.

- Chapters 1–3: confirm deployment architecture, prerequisites, first boot and provider configuration. Check actual provider access, budget limits and secret separation.
- Chapters 4–6: record task scope, goals, budget, operator handoff and exploration graph provenance.
- Chapter 7: require reproducible, sanitized evidence.
- Chapter 8, p. 48: custom skills use name and description frontmatter and a procedure body. Review MCP permissions and external content trust boundaries.
- Chapter 9, pp. 51–53: inspect interception rules, target approvals, approval records and noise governor. Manual strict profile: 20 requests/min, 3 concurrent connections, 30-second cooldown and 120-second retry backoff. These are documented defaults, not permission to generate traffic.
- Chapter 10, p. 54: verify network namespace, filesystem isolation, CPU/memory/time caps and ephemeral execution. Degraded isolation or ARTEX_ALLOW_UNISOLATED=1 is a production blocker. Check TLS, access controls and API key rotation.
- Chapters 11–12: inspect runner health and resource use; reproduce faults in owned lab environments.
- Chapter 13, p. 64: explicit boundaries, success criteria and one target per task.
- p. 77: use only with explicit authorization.
