---
name: mcp-server-builder-security-governor
description: Enterprise-grade Model Context Protocol (MCP) server scaffolder, JSON-RPC 2.0 runtime validator, tool-poisoning defense system, and least-privilege security governor for Agensi.io.
version: 1.0.1
tags: [mcp, security, backend, json-rpc, enterprise, api, governance]
triggers:
  - "build mcp server"
  - "mcp security audit"
  - "generate mcp tool schema"
  - "mcp governance"
  - "model context protocol server"
allowed-tools:
  - Read
  - Write
  - Bash(python3 *)
---

# MCP Server Builder & Security Governor

## Overview
The **MCP Server Builder & Security Governor** is an enterprise-grade skill designed to scaffold, audit, and secure Model Context Protocol (MCP) servers operating over JSON-RPC 2.0. It enforces rigorous zero-trust security postures, preventing tool-poisoning, path traversal, prompt injection, and PII leakage across agentic workflows.

---

## 5-Stage MCP Engineering & Governance Protocol

### Stage 1: Tool Schema Contract Design
- Define all tool capabilities using strict JSON-RPC 2.0 method calls (`tools/list`, `tools/call`).
- Enforce explicit parameter type definitions, descriptions, and required fields in JSON schema format.
- Prohibit wildcard argument pass-throughs or unconstrained shell/filesystem inputs.

### Stage 2: Zero-Trust Auth & RBAC Scoping
- Associate every registered tool with a mandatory role-based access control (RBAC) permission scope (e.g., `read:filesystem`, `write:database`).
- Validate incoming client session tokens against allowed scopes before executing tool handlers.
- Reject unauthenticated or over-permissioned requests immediately with standard JSON-RPC error `-32603`.

### Stage 3: PII Masking & Output Sanitization
- Inspect all tool execution outputs using deterministic regex patterns to detect and redact sensitive data (Credit Cards, Social Security Numbers, API Keys, Passwords, Email Addresses).
- Replace detected PII tokens with secure masking indicators (e.g., `[REDACTED_CREDIT_CARD]`, `[REDACTED_API_KEY]`).
- Prevent sensitive runtime configurations or environment variables from leaking into tool response payloads.

### Stage 4: Tool-Poisoning / SSRF / Path-Traversal Audit Gate
- Scan tool input arguments and docstrings for prompt-injection markers, jailbreak strings, and hidden instructions (`ignore previous instructions`, `system override`).
- Validate filesystem paths against absolute root boundaries to eliminate path traversal vulnerabilities (`../` attacks).
- Verify outgoing network URLs against restricted private IP ranges (RFC 1918) to prevent Server-Side Request Forgery (SSRF).

### Stage 5: Deployment & Client Config (`mcp.json`)
- Generate compliant `mcp.json` client configuration files for automatic discovery and stdio/HTTP transport binding.
- Run built-in self-test verification suites prior to server activation to ensure 100% test coverage and zero runtime tracebacks.
- Establish structured JSON audit trails for every incoming request, tool execution, security check, and response payload.

---

## Execution Instructions for Agents

When executing this skill:
1. Parse the user request to identify target tool definitions, permissions, and operational constraints.
2. Invoke the standalone Python 3 MCP Server Scaffolder & Security Governor CLI (`app.py`) to generate compliant server templates and audit existing manifests.
3. Validate output files against the 5-stage protocol and present the final security score (0-100) and `mcp.json` configuration.
4. Ensure zero placeholders (`TODO`, `TBD`, `pass`) exist in generated production code.

---

## Security & Privacy Scope
- **Allowed Tools (Least Privilege):** `Read, Write, Bash(python3 *)`
- **Execution & Privacy Disclosure:** 100% offline MCP JSON-RPC 2.0 scaffolder and static security auditor.




