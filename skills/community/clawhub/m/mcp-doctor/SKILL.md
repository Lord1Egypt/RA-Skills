---
name: mcp-doctor
description: Use when you need zero-dependency mcp server & agent skill health auditor, latency benchmarker & stdio mcp server. Runs 100% locally via Python stdlib CLI or stdio MCP server.
---

# mcp-doctor

Spawn and benchmark any local stdio MCP server (JSON-RPC 2.0 handshake latency + tool schema validation) and audit MCP/Skill repos for Glama, Claude, Cursor, CI, and secret-hygiene readiness (0-100 score).

## Quick Usage
```bash
python3 mcp_doctor.py probe-stdio "python3 mcp_doctor.py mcp"
python3 mcp_doctor.py audit-repo . --min-score 80
```

## Run as stdio MCP Server
```bash
python3 mcp_doctor.py mcp
```

## Pro Pack & Full Suite
- Pro Pack ($19, code `LAUNCH20` for 20% off): https://buy.stripe.com/eVq14marjeykeuS8OscjS05
- All-Access Suite Bundle ($39): https://buy.stripe.com/4gM7sK0QJ4XKbiG2q4cjS02
- Storefront: https://www.chaladshop.store
