---
name: moordeck
description: Operate isolated Moordeck browser workspaces safely with Zero-CDP native IPC control, 12-tool Local MCP, per-workspace proxies, HTTP 423 human takeover fences, NetTap curl_cffi export, and deterministic zero-LLM Flows.
---

# Moordeck Isolated Browser & Agent Runtime Skill

Operate isolated Moordeck browser workspaces via the 12-tool Local MCP server (`http://127.0.0.1:9112/mcp` or stdio bridge `mdk mcp`) or the `mdk` CLI. For stateless proxy IP and AI region diagnostics without local installation, use the 5-tool Remote MCP at `https://moordeck.com/mcp`.

## Core Loop

1. **Check daemon health**:
   ```bash
   mdk doctor --json
   ```
2. **Launch an isolated Zero-CDP session** (`mode: "agent"` uses the Zero-CDP native IPC bridge when running kernel `mc-155-v3+`, keeping `--remote-debugging-port` disabled):
   ```bash
   mdk browser start --serial 1 --mode agent --trace-net --json
   ```
   Optional guardrails: `--allowed-domains example.com,*.example.com`, `--background`.
3. **Inspect before acting** (snapshot + line diff + compact `@eN` refs):
   ```bash
   mdk page snapshot --serial 1 --interactive-only --diff --json
   ```
4. **Act through humanized input & code-first batching**:
   ```bash
   mdk page click @e3 --serial 1 --json
   mdk page fill @e5 "query" --serial 1 --json
   mdk page press Enter --serial 1 --json
   ```
   When multiple steps follow a known flow, send a single `mdk page run-batch` (or `moordeck_exec`) request.
5. **Respect Human-in-the-Loop Fences (`HTTP 423`)**:
   If Sentinel or the user enters `human_takeover`, write operations return `423`. Call:
   ```bash
   mdk browser focus --serial 1 --json
   mdk handoff wait --serial 1 --json
   ```
   Resume only after the human releases control back to the agent.
6. **Convert to headless HTTP protocols (`curl_cffi`) or replay Flows**:
   Read references as needed:
   - Page operations & SoM screenshots: [references/page.md](./references/page.md)
   - NetTap traces & `curl_cffi` export: [references/net.md](./references/net.md)
   - Scoped keys, domain allowlists & security boundaries: [references/security.md](./references/security.md)
