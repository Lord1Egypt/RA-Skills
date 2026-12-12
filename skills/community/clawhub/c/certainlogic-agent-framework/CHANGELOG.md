# Changelog

## v1.2.0 — 2026-12-11

- **Security fix**: Replaced `subprocess.run(..., shell=True)` with `shell=False` + `shlex.split()` in AgentPathfinder tool executor to eliminate shell injection vector
- **Security fix**: Replaced `exec(compile(...))` with Python closure factory in timechain faculty generation — no dynamic code execution
- Updated `.clawhubignore` to exclude build artifacts from published package

## v1.1.0 — 2026-11-22

- Added AgentPathfinder v1.3.2 (HMAC-SHA256 audit trails on every tool call)
- Updated NOTICE.md with AgentPathfinder attribution
- Updated SKILL.md with pathfinder layer in file tree and breakdown

## v1.0.0 — 2026-11-22

- Initial release
- Agent identity (SOUL.md) + execution cycle (AGENTS.md) + MEMORY.md
- Cypher Tempre Timechain v3.30.08 bundled (MIT — attribution in NOTICE.md)
- 6 quality gate scripts: assumptions_check, production_gate, delivery_verify, secret_guard, heartbeat_batch, hermes_link
- BSL 1.1 license (framework) with Change Date 2032-11-22
- Hermes integration linker
- Service integration docs (Brain API, Timechain)
