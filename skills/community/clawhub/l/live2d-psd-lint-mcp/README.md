# live2d-psd-lint-mcp

<!-- mcp-name: io.github.Peternil91/live2d-psd-lint-mcp -->

[![live2d-psd-lint-mcp MCP server](https://glama.ai/mcp/servers/Peternil91/live2d-psd-lint-mcp/badges/score.svg)](https://glama.ai/mcp/servers/Peternil91/live2d-psd-lint-mcp)

Local Model Context Protocol (MCP) stdio server for validating Live2D Cubism PSD layer manifests before rigging: canonical 7-part group checks, `_L` / `_R` anatomical symmetry pairing, layer hygiene diagnostics, and deterministic rig readiness scoring (`0-100`).

Zero external API keys and zero outbound network calls required.

## Glama MCP Listing

You can inspect tool schemas, quality ratings, and try `live2d-psd-lint-mcp` online via the [Glama MCP server listing](https://glama.ai/mcp/servers/Peternil91/live2d-psd-lint-mcp) and [MCP Inspector](https://glama.ai/mcp/inspector) before installing locally.

## Included Tools

| Tool | Purpose |
| --- | --- |
| `lint_live2d_manifest` | Validate canonical 7-part groups (`head`, `face`, `eyes`, `mouth`, `hair`, `body`, `accessories`), layer naming safety, duplicates, folder nesting depth (`<= 4`), opacity/dimension hygiene, and `_L`/`_R` pairing. |
| `check_symmetry_pairs` | Inspect anatomical `_L` / `_R` suffixes and return matched pairs alongside any unpaired left/right layers. |
| `score_rig_readiness` | Compute a deterministic `0-100` readiness score with tier (`ready`, `needs_cleanup`, `incomplete`) and actionable errors/warnings. |

## Installation

```bash
pip install live2d-psd-lint-mcp
```

Or run locally from source:

```bash
pip install -e .
live2d-psd-lint-mcp
```

## MCP Client Configuration (Claude Desktop / Cursor / VS Code)

```json
{
  "mcpServers": {
    "live2d-psd-lint": {
      "command": "live2d-psd-lint-mcp"
    }
  }
}
```

## Input Format

Each tool accepts a `layers` array of layer descriptors:

```json
[
  { "name": "Face_Base", "group": "face", "depth": 1, "width": 1024, "height": 1024, "opacity": 1.0 },
  { "name": "Eye_L", "group": "eyes", "depth": 2, "width": 256, "height": 256, "opacity": 1.0 },
  { "name": "Eye_R", "group": "eyes", "depth": 2, "width": 256, "height": 256, "opacity": 1.0 },
  { "name": "Mouth_Open", "group": "mouth", "depth": 2, "width": 180, "height": 120, "opacity": 1.0 },
  { "name": "Mouth_Closed", "group": "mouth", "depth": 2, "width": 180, "height": 80, "opacity": 1.0 },
  { "name": "Hair_Front", "group": "hair", "depth": 1, "width": 1024, "height": 900, "opacity": 1.0 },
  { "name": "Hair_Back", "group": "hair", "depth": 1, "width": 1024, "height": 1200, "opacity": 1.0 },
  { "name": "Body_Torso", "group": "body", "depth": 1, "width": 1200, "height": 1400, "opacity": 1.0 }
]
```

## Local Linting vs. MakeVTuber Web Studio

Use `live2d-psd-lint-mcp` locally inside MCP-compatible AI assistants or CI pipelines to catch missing groups, unpaired `_L`/`_R` layers, and naming issues offline.

To prepare character assets in the browser — generating 2D character art on a clean white background, building 4-state PNGTuber sprites, or running progressive Live2D PSD layer splitting into 20+ rig-ready named layers with occlusion inpainting — visit [MakeVTuber](https://makevtuber.com/).

- Documentation: [makevtuber.com/docs/langchain](https://makevtuber.com/docs/langchain)
- Layer Splitter: [makevtuber.com/live2d-layer-splitter](https://makevtuber.com/live2d-layer-splitter)
- Public 1K 20-layer sample PSD: [Peternil91/makevtuber-live2d-psd-samples](https://github.com/Peternil91/makevtuber-live2d-psd-samples)
- Privacy Policy: [makevtuber.com/privacy-policy](https://makevtuber.com/privacy-policy)
- Contact: `hello@makevtuber.com`

## License

MIT — Copyright (c) 2026 sora / Peternil91
