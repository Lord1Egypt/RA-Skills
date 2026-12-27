# AI Girlfriend Creator

MCP skill for creating, designing, and chatting with a custom AI girlfriend on **[Sloane](https://www.sloane.world)**.

Two paths to a companion:

1. **Match to an existing persona** from Sloane's 80+ hand-built roster via `search_personas` at `sloane.world/mcp`
2. **Build from scratch** via the slider-based builder at [sloane.world/build-your-ai-girlfriend](https://www.sloane.world/build-your-ai-girlfriend)

Identity-locked faces (per-persona LoRA) — your custom girl looks the same across every photo. Free tier available, no card required.

## Install

```
npx skills@1.12.2 add maywood-digital/ai-girlfriend-creator@v1.1.0
```

Both pins are exact and reproducible:

- `skills@1.12.2` pins the installer to a specific published npm version so the installer code can't change between your audit and your install.
- `@v1.1.0` pins the skill to the matching git release tag (not the mutable `main` branch) so the skill content is also frozen at the version you reviewed.

To upgrade later, bump both pins deliberately — check the latest installer at [npmjs.com/package/skills](https://www.npmjs.com/package/skills) and the latest skill release at [GitHub Releases](https://github.com/maywood-digital/ai-girlfriend-creator/releases), review the diffs, then update the command.

## Related skills

- [`ai-companion-finder`](https://github.com/maywood-digital/ai-companion-finder) — pure discovery / finder for the 80+ roster

## License

MIT-0
