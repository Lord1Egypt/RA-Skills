# warp-oz

Review: 2026-12-19 · Client checks: not run · Contract: [products.md](../products.md).

**Oz CLI, cloud runtime and SDK/API** · Evidence: `documented-subset` · Runtime: `not-run`.

Oz is Warp's CLI/cloud/SDK agent runner (`oz`, formerly `warp-cli`; marked as a supported legacy interface alongside **Warp Factories**), not an alias for Warp Desktop UI state. Inventory repository `AGENTS.md`/`WARP.md` (with `WARP.md` taking priority when both exist in a directory) and `~/.agents/AGENTS.md`, Skills (`SKILL.md` in `.agents/skills/`, `.warp/skills/`, `~/.agents/skills/`, `WARP_SKILL_DIRS`, or `--skill`), Oz run environment/MCP definitions (`--mcp` UUID, managed integration ID, inline JSON, or file path), and agent profiles; rebind working directories and secret names for the cloud runner, keep scheduled jobs unregistered until approved, and exclude cloud session logs/tokens.

Official sources: [1](https://docs.warp.dev/agents/cli/oz-cli/) · [2](https://docs.warp.dev/platform/overview/) · [3](https://docs.warp.dev/agents/capabilities/rules/)
