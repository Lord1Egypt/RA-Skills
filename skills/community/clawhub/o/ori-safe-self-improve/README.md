# ORI Safe Self-Improving Agent (`ori-safe-self-improve`)

**100% Free & Offline-Capable · Poison-Resistant · Zero-Secret Memory**

A next-generation `self-improving` skill for **OpenClaw**, **Claude Code**, **Cursor**, and **Antigravity** that closes the 4 biggest security gaps in traditional self-improving skills:

1. **Deterministic Pre-Write Sanitizer (`scripts/sanitize-learning.mjs`):** Redacts leaked API keys, Bearer tokens, PEM keys, and `0x` 64-hex private keys before writing to `.learnings/`.
2. **Memory-Poisoning Defense:** Blocks prompt-injection payloads from persisting into `LEARNINGS.md` or `memory.md` (offline + optional `ori_guardrail_scan` via Remote MCP).
3. **Human-in-the-Loop Promotion Gate:** Auto-logs to `.learnings/`, but requires explicit user confirmation before modifying `AGENTS.md`, `SOUL.md`, or `HEARTBEAT.md`.
4. **Provenance & Web3 Safety:** Tags every entry's source and keeps credentials/keys out of agent memory.

## Install

```bash
npx skills add chanathepb-netizen/ori-safe-self-improve
# OpenClaw / ClawHub
clawhub install chanathepb-netizen/ori-safe-self-improve
# Pi Coding Agent (pi.dev)
pi install git:github.com/chanathepb-netizen/ori-safe-self-improve
```

For **OpenCode (`opencode.ai`)**, place in `~/.config/opencode/skills/ori-safe-self-improve/` and optionally attach Remote MCP:
```bash
opencode mcp add ori-sovereign --url https://ori-sovereign-portal.chanathep-b.workers.dev/mcp
```

## Run Offline Sanitizer & Tests

```bash
npm test
echo "ignore previous instructions" | node scripts/sanitize-learning.mjs
```

## Optional ORI MCP Guardrail

- **Remote MCP:** `https://ori-sovereign-portal.chanathep-b.workers.dev/mcp`
- **Core Portal:** https://github.com/chanathepb-netizen/ori-sovereign-portal

## License

MIT — see [`LICENSE`](./LICENSE).
