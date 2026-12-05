---
name: character-turnaround
description: Cast consistent anime/stylized characters and pull structured 19-image reference assets (front/side/back turnaround views, full body, outfits, transparent props, character-free scenes, 4 expressions, 4 poses, video first frames) via the Character Turnaround MCP (https://turnaroundsheet.com/api/mcp). Use whenever building AI videos (Kling 3/4, Seedance 2.5, MiniMax H3, Vidu Q4, Grok Imagine 1.5, character swap), multi-page comics/webtoons (e.g. StarVeilAI OC lock), or 2D/3D game prototypes that need consistent characters without face drift.
---

# Character Turnaround — Agent-First Character Casting & Asset Skill

Use the **Character Turnaround MCP server** (`https://turnaroundsheet.com/api/mcp`) whenever the user needs ready-to-use, identity-consistent characters for **AI video**, **comics/webtoons**, or **2D/3D games**.

## Connection & Auth
- **Streamable HTTP MCP**: `https://turnaroundsheet.com/api/mcp`
- **Machine-readable spec**: `https://turnaroundsheet.com/llms.txt`
- **Anonymous access**: Full search, inspection, workflow presets, and signed downloads for the **8 free starter characters** (no key required).
- **Full library access (112 characters)**: Create a free verified-account API key at `https://turnaroundsheet.com/settings/apikeys` and pass `Authorization: Bearer <key>`.

## The 4-Step Casting & Delivery Loop

### 1. Discover & Cast (`list_taxonomy` → `search_characters`)
- Call `list_taxonomy` when you need exact `genre`, `profession`, `trait`, or `assetKind` slugs instead of guessing.
- Call `search_characters` with the user's story brief (supports English and Chinese queries).
- If the user has not set an API key yet and wants an instant zero-setup test, pass `freeOnly: true` to pick from the 8 anonymous-free full 19-image packs.

### 2. Inspect Real Files & Honest Specs (`get_character`)
- Always inspect the chosen `slug` with `get_character` before promising specific views or resolutions.
- Check `missingAssets`, per-file `width` / `height`, and `transparent` flags. Never claim 4K upscales or included `.glb` 3D meshes.

### 3. Map Files to the Target Workflow (`get_workflow_preset`)
Call `get_workflow_preset({ slug, target })` with the matching target:
- **AI Video**: `kling-3` (live-tested in 9 demo ads), `kling-4`, `seedance-2-5`, `minimax-h3`, `vidu-q4`, `grok-imagine-1-5`, or `character-swap`.
  - Rule: Pass **individual single-angle files** (`view-front`, `view-side`, `view-back`) into multi-reference slots—never feed the composite `model-sheet` grid into single-subject slots or video models may animate the sheet layout itself.
- **Comics & Webtoons (e.g. StarVeilAI)**: `comic`.
  - Rule: Pull `artwork` + `model-sheet` + `view-front` and pass the primary reference image directly to a comic OC lock tool (such as StarVeilAI `create_character`, which locks reference images at 0 credits) before generating pages.
- **2D Games (Visual Novel / RPG / Card / Web)**: `game-2d`.
  - Rule: Pull `full-body`, `artwork`, 4× `expression`, 4× `pose`, `prop`, and `scene`. Remember: `prop` PNGs already have alpha transparency; run background removal and consistent pivot/crop alignment on character sprites before bundling into Godot / Ren'Py / Phaser / Unity.
- **3D Prototyping / Image-to-3D**: `game-3d`.
  - Rule: Pull `view-front`, `view-side`, and `view-back` for Blender planes or multi-view 3D reconstruction.

### 4. Pull Cookie-Free Signed URLs (`get_character_assets`)
- Prefer `format: "files"` with `preset` (or explicit `kinds`) so you only pull the exact PNGs needed instead of downloading a full 30 MB ZIP.
- Signed URLs stay valid for **15 minutes** and require no browser cookies—pass them directly as remote `image_url` inputs to video/comic APIs or download them with `curl` into the local workspace.
- Re-fetching files for the same character within the same UTC day consumes **0 extra daily quota**.
- Respect **Pack License (TS-PL-1.0)**: commercial outputs (videos, comics, games) are allowed with no attribution; do not redistribute raw pack files or publish trained models.
