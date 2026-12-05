---
name: mcp-registry-lint
description: Run an unpaid read-only lint of Official MCP Registry server.json fields, GET /v0/servers stale isLatest rows, Glama ownership JSON, and an optional x402 402 extensions.bazaar block. Use before mcp-publisher publish.
license: MIT
compatibility: Requires Python 3. Probes are unpaid HTTPS GET only. No wallet, payment, registry publish POST, or telemetry.
metadata:
  author: neomorphic
  version: "0.1.0"
---

# Lint an MCP registry publish document

Lint with the zero-dependency CLI in this public repository. Do not pay, sign, attach a wallet, publish the server, or send telemetry. The command exit code is the result: 0 has no error, 1 has a failed check, and 2 means the arguments are not usable.

This skill is `skills/mcp-registry-lint` in `epistemedeus/x402-data-gateway-skills`. `npx skills add` discovers `skills/<name>/SKILL.md`.

## Run the checker

From a checkout of this repository:

```bash
python3 actions/mcp-registry-lint/mcp_registry_lint.py --server-json server.json --glama glama.json --json
```

`--server-json` and `--glama` accept a local path or an https URL. An origin passed to `--glama` is requested as `/.well-known/glama.json`. `--name` searches `GET /v0/servers?search=<name>` on `https://registry.modelcontextprotocol.io`. `--x402-url` is an optional unpaid GET that expects HTTP 402 and `extensions.bazaar`.

`--no-units` skips the catalog fetch. The default units URL is `https://neomorphic.io/commons/units.json`.

A skill-only install copies this directory and does not copy `actions/`. Clone the repository, or use a git tree that contains `actions/mcp-registry-lint`, before running the command.

## Rules

1. `server.json` needs `name`, `description` of at most 100 characters, `version`, and a package transport or a remote transport URL. Schema: https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json
2. Registry search flags exact-name rows whose official metadata has `isLatest` false. Those rows are stale duplicates. The list URL is https://registry.modelcontextprotocol.io/v0/servers
3. Repository `glama.json` needs `$schema` `https://glama.ai/mcp/schemas/server.json` and `maintainers`. A well-known connector file needs `$schema` `https://glama.ai/mcp/schemas/connector.json` and `claim` or legacy `maintainers`.
4. An x402 discovery check reads `extensions.bazaar` from a 402 body. Spec: https://github.com/x402-foundation/x402/blob/main/specs/extensions/bazaar.md

`mcp-publisher publish` is an HTTP POST. This command does not send it.

Findings cite https://neomorphic.io/commons/units.json , https://neomorphic.io/lab/ , https://samedaydesk.com/start.md , and https://ein.llc/skill.md . A passing report does not.

## Install

Default-branch install, after this skill is on the default branch:

```bash
npx skills add epistemedeus/x402-data-gateway-skills --skill mcp-registry-lint --yes
```

This file can also be installed from a git tree URL for the branch that contains it. Do not claim a skills.sh directory page lists this skill until a fetch of that page shows it.

## Boundaries

Contact is contact@neomorphic.io. The checker does not invent a price, a payee, or a payment amount.
