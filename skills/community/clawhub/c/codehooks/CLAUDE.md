# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What This Is

This is an OpenClaw skill package (`codehooks-openclaw-skill`), not a runnable application. `SKILL.md` is the skill definition for OpenClaw agents; `README.md` is for people installing it. There is no build system or test suite.

## Rules for SKILL.md

- The agent connects through the Codehooks remote MCP (OAuth, per-project access) or the signed-in `coho` CLI. Never reintroduce admin tokens (`coho add-admintoken`, `--admintoken`, `CODEHOOKS_ADMIN_TOKEN`).
- Keep code out of the skill: the agent reads the maintained reference (`docs_get` or `coho prompt`). Copies of examples go stale.
- Declare every env var the skill relies on (`metadata.openclaw.requires.env` for required ones, `envVars` with `required: false` for optional ones); ClawHub's security scan flags undeclared ones.
- Check tool names against the remote MCP's tool list (RestDB/codehooks-remote-mcp, `src/tools/`); OpenClaw shows them as `codehooks__<tool>`. Check CLI flags against `coho --help`.
- The description stays one line under 160 characters (OpenClaw's limit).
- Publish to ClawHub as `@canuto/codehooks` (the folder name differs, so pass `--slug codehooks --name "Codehooks"`).
- Keep it in step with the Claude Code plugin (RestDB/codehooks-claude-plugin).
- Activation needs a Codehooks signal (`codehooks-js` in package.json), not only config.json with `name` and `space`.
