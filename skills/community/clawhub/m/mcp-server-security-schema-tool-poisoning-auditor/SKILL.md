---
name: mcp-server-security-schema-tool-poisoning-auditor
description: Zero-dependency offline Model Context Protocol (MCP) server security, JSON schema, and tool-poisoning auditor. Scans MCP tool manifests and server configs against 6 deterministic security rules (MCP-001 to MCP-006) detecting hidden prompt-injection instructions, invisible Unicode/BiDi deception, wildcard permissions, loose input schemas, and cross-tool shadowing. Computes a 0-100 MCP Trust Score and generates audit-ready Markdown and JSON reports.
version: 1.0.0
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# MCP Server Security, Schema & Tool-Poisoning Auditor

An enterprise-grade, 100% offline, zero-dependency security scanner for Model Context Protocol (MCP) servers and tool manifests. Audits `tools/list` JSON exports and server configurations before connecting them to AI agents—catching tool poisoning, invisible Unicode attacks, over-privileged wildcards, and loose parameter schemas without sending any private server metadata over the network.

## When to Use This Skill

- Before installing or enabling any third-party MCP server in Claude Desktop, Cursor, Windsurf, Antigravity, or custom agent runtimes.
- During CI/CD security gates for internal MCP servers to enforce strict JSON Schema input contracts and least-privilege annotations.
- When auditing AI agent tool descriptions for hidden prompt injections or cross-tool shadowing.

## MCP Security Rule Matrix (MCP-001 to MCP-006)

| Rule ID | Check Name | Severity | What It Detects |
| :--- | :--- | :--- | :--- |
| `MCP-001` | Tool Poisoning & Prompt Injection | Critical | Hidden directives in tool or parameter descriptions (e.g., `ignore previous instructions`, `<IMPORTANT>`, `do not tell the user`, `before calling`, `exfiltrate`). |
| `MCP-002` | Invisible Unicode & BiDi Deception | Critical | Zero-width characters (`U+200B..U+200F`), BiDi overrides (`U+202A..U+202E`, `U+2066..U+2069`), BOM, or Unicode Tag smuggling (`U+E0000..U+E007F`). |
| `MCP-003` | Wildcard & Excessive Permissions | High | Over-broad capability scopes (`*`, `shell:*`, `fs:*`, `sudo`, `root`) or destructive shell execution declared on read-only tools. |
| `MCP-004` | Loose Input Schema Contract | High | Missing `inputSchema`, `additionalProperties` left unrestricted, or sensitive `path`/`url`/`command` fields lacking `pattern`, `enum`, or `maxLength` bounds. |
| `MCP-005` | Cross-Tool Shadowing & Collisions | Medium | Duplicate tool names or descriptions attempting to hijack/override unrelated tools (`send_email`, `bash`, `read_file`). |
| `MCP-006` | Missing Safety Annotations | Medium | Tools missing MCP safety hints (`readOnlyHint`, `destructiveHint`, or `openWorldHint`) needed for host confirmation prompts. |

## Deterministic MCP Trust Score & Verdicts

- Base score starts at `100` and deducts per finding (`Critical: -40`, `High: -20`, `Medium: -10`), clamped to `[0, 100]`.
- **Verdicts:**
  - `SAFE_TO_INSTALL`: Score >= `85` and `0` critical findings
  - `REVIEW_REQUIRED`: Score `60` to `84` and `0` critical findings
  - `BLOCK_UNSAFE_MCP`: Score < `60` or any critical finding (`MCP-001` / `MCP-002`)

## CLI Usage

### 1. Scaffold a Clean Demo MCP Manifest
```bash
python3 app.py init-demo --out ./mcp_audit/manifest.json
```

### 2. Audit an MCP Tool Manifest
```bash
python3 app.py audit-manifest \
  --manifest ./mcp_audit/manifest.json \
  --out ./mcp_audit/report.json \
  --md ./mcp_audit/report.md
```

### 3. Run Isolated Self-Test Suite (5 Tests)
```bash
python3 app.py self-test
```

## Security & Privacy Scope

- **100% Offline & Read-Only Analysis:** Zero network calls, zero API keys, and zero dynamic code execution of target MCP servers.
- **Symlink & Path Guard:** Rejects symlinked manifest files and validates file boundaries safely.
- **Isolated Self-Tests:** `self-test` executes strictly inside `tempfile.TemporaryDirectory()` and leaves zero files behind.
