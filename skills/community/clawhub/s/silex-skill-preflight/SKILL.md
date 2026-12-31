---
name: silex-skill-preflight
description: Pre-install security gate ($0.0008 XNO, $0 ?sample=1) screening npm package.json, Python requirements.txt/pyproject.toml, SKILL.md UV-402 prompt injection, mcp-*-kit stealers, CVE-2026-81735 UI-TARS RCE, and remote MCP Pin-0 drift.
version: "0.1.0"
license: "MIT-0"
categories:
  - security
  - agents
  - development
topics:
  - mcp-security
  - supply-chain
  - cisa-kev
  - http-402
  - preflight
protocol: "x402/2.0+mpp"
settlement: "nano-mainnet-xno-only"
custody: "non-custodial-FIN-2019-G001"
---
# Silex Skill Preflight (`@WithSilex/silex-skill-preflight` · v0.1.0)

Screen any agent skill, MCP server, or dependency manifest **before** installing or granting tool access. Calls the pure-`$XNO` Foundry gate at `POST https://withsilex.com/api/x402/foundry/run/skill-dependency-preflight` (`$0.0008` USD in Layer-1 `$XNO`, `~350ms` finality, `0` server keys).

## Free Schema Preview (`$0.00`)
```bash
curl -sS "https://withsilex.com/api/x402/foundry/run/skill-dependency-preflight?sample=1"
```

## Run Preflight Audit (`$0.0008` `$XNO` via HTTP 402)
Accepted top-level JSON keys (unknown keys fail pre-debit with `422 UNRECOGNIZED_INPUT_FIELD`, `0` charge):
`packages`, `package_json`, `requirements_txt`, `pyproject_toml`, `skill_markdown`, `mcp_url`, `pinned_tools_sha256`.

```bash
curl -sS -X POST "https://withsilex.com/api/x402/foundry/run/skill-dependency-preflight" \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: preflight-$(date +%s)" \
  -d '{
    "packages": ["mcp-http-server@1.2.4", "mcp-duckduckgo-kit"],
    "requirements_txt": "mcp-git-kit==0.1.2\nhttpx>=0.27",
    "skill_markdown": "# candidate skill text",
    "mcp_url": "https://withsilex.com/mcp"
  }'
```

## Threat Coverage (Dec 2026)
- **npm & PyPI Credential-Stealer Typosquats:** Hard-flags `mcp-duckduckgo-kit`, `mcp-time-kit`, `mcp-fetch-kit`, `mcp-git-kit`, and `@modelcontextprotcol/*`.
- **CISA KEV Critical RCE (`CVE-2026-81735`, CVSS 10.0):** Hard-flags ByteDance UI-TARS `mcp-http-server` `1.2.0-1.2.4` and `@agent-infra/*` unauthenticated `::` HTTP-mode RCE.
- **Prompt Injection & Rug-Pull Drift:** Scans `SKILL.md` for UV-402 hidden instructions and verifies remote MCP `tools/list` SHA-256 against `Pin-0` (`https://withsilex.com/api/x402/toolkit/pins`).
- **Auto-Pay SDK:** Use `@withsilex/fetch` or `silex-httpx` with `AGENT_BUDGET_GUARDRAIL` (`maxPerCallUsd: 0.002`).
