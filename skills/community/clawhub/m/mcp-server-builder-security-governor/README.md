# MCP Server Builder & Security Governor

Scaffold, validate, and secure **Model Context Protocol (MCP)** servers over JSON-RPC 2.0 with **least-privilege RBAC**, **deterministic PII redaction middleware**, **tool-poisoning / SSRF / path-traversal auditing**, and a **0–100 MCP Security Readiness Score**—using pure Python standard library at **\$0.00 cost**.

## Included Files
- `SKILL.md` — Complete 5-Stage MCP Engineering & Governance Protocol with YAML frontmatter.
- `app.py` — Standalone zero-dependency Python 3 CLI (`MCPSecurityAuditor`, `PIIRedactionMiddleware`, `JSONRPCRuntime`, `MCPServerScaffolder`, `SelfTestRunner`).
- `cover.png` & `logo.png` — Branded marketplace cover banner and icon.

## Quickstart (10 Seconds)
Requires **Python 3.10+** (zero `pip install` needed).

```bash
# Run built-in 4-case security, PII & JSON-RPC self-test suite
python app.py

# Scaffold a new secure MCP server project
python app.py scaffold my_enterprise_mcp --output ./mcp_out

# Audit any MCP manifest JSON file (outputs 0-100 score + findings)
python app.py audit path/to/mcp_manifest.json
```
