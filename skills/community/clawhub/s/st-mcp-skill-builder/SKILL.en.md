---
name: mcp-skill-builder
description: "Generates a complete MIT skill package and a stdio JSON-RPC MCP server from a task description. Keywords: mcp, generator, skill, scaffold, json-rpc, генератор."
license: MIT
---

# Skill MCP Builder — skill and MCP server generator

## What it does

Turns a one-line description into a publishable package: `SKILL.md` and `SKILL.en.md`, a working
CLI script, a stdio JSON-RPC MCP server (`initialize`, `tools/list`, `tools/call`),
`package.json`, `server.json`, `glama.json`, `install.sh`, `LICENSE`, `README.md`,
`README.en.md`, `INSTALL.md` and an example.

The generated server answers `initialize`, lists tools and calls a `_demo` tool — enough to
wire it into an agent and verify it.

## Запуск

```bash
python3 skills/skill-mcp-builder/scripts/skill_mcp_builder.py --name "lead-form-check" --desc "Проверка формы заявки" --demo
python3 skills/skill-mcp-builder/scripts/skill_mcp_builder.py --demo
```

## Демо

Собирает пакет lead-form-check: SKILL.md, скрипт, MCP-сервер, package.json, server.json, glama.json, install.sh.

## Notes

The code and the texts of this skill are original and written from scratch; the licence is MIT. The skill works fully offline: standard library only, no API keys, no network calls.

## Permissions

- **Read:** only the input passed by the caller and files named in explicit arguments;
- **Write:** only the report file at the path given in `--out` (the caller chooses the path); no other file is created or modified;
- **Network:** disabled — the skill makes no network calls and needs no API keys;
- **Delete:** none — nothing is deleted;
- **External programs:** none.
- **Secrets:** never read and never logged;
- **Outside the given file:** nothing is changed, system directories are never read.
