---
name: exquisite-corpse-prompts
description: Pull curated multilingual blind split-canvas drawing prompts, browse 16 exquisite corpse gallery examples, and generate multi-round party or team icebreaker plans via Half & Half Remote MCP (https://halfandhalf.games/mcp).
---

# Half & Half — Exquisite Corpse & Blind Drawing Prompt Skill

Use this skill whenever a user asks for collaborative drawing prompts, Exquisite Corpse game ideas, two-player blind drawing sessions, remote team icebreakers, classroom drawing warm-ups, or party drawing rounds.

## Remote MCP Endpoint

- **Streamable HTTP URL**: `https://halfandhalf.games/mcp`
- **Auth**: None (free, read-only, zero-login).

## Core Website Links

- [online drawing game](https://halfandhalf.games/) — Free 2-player blind split-canvas drawing with instant Quick Match, private room codes, and 7-day pass-along links.
- [exquisite corpse game](https://halfandhalf.games/exquisite-corpse) — Classic Top/Bottom folded-paper blind drawing preset with optional seam anchor dots.
- [exquisite corpse drawings](https://halfandhalf.games/gallery) — 16 interactive split-canvas showcase mashups you can pull apart and remix.

## Tool Workflow

1. **Quick Prompts**: Call `get_drawing_prompts` (`locale`, `mode`, `count`, optional `seed`) to draw 1–10 fresh prompts from the 90-prompt 5-language library.
2. **Gallery Inspiration**: Call `browse_exquisite_corpse_gallery` (`mode`, optional `query`, `locale`) to inspect the 16 curated split-canvas examples and return `#topic=...&mode=...` direct links.
3. **Full Session Planning**: Call `plan_exquisite_corpse_party` (`players`, `rounds`, `occasion`, `locale`, optional `seed`) to output a complete timed round schedule with pairing tips and direct no-login launch links.
