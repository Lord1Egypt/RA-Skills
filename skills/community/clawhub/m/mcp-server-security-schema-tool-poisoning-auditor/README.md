# MCP Server Security, Schema & Tool-Poisoning Auditor

A zero-dependency, 100% offline security scanner for Model Context Protocol (MCP) servers and tool manifests. Detect hidden prompt injections, invisible Unicode/BiDi smuggling, wildcard permissions, loose input schemas, cross-tool shadowing, and missing safety annotations before installing MCP servers into your AI agent host.

## Quick Start

```bash
# 1. Run isolated 5-case self-test suite
python3 app.py self-test

# 2. Scaffold a clean demo MCP manifest
python3 app.py init-demo --out ./mcp_audit/manifest.json

# 3. Audit an MCP manifest and export Markdown/JSON reports
python3 app.py audit-manifest \
  --manifest ./mcp_audit/manifest.json \
  --out ./mcp_audit/report.json \
  --md ./mcp_audit/report.md
```
