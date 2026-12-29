---
name: live2d-psd-lint
description: Validate Live2D Cubism PSD layer manifests before rigging using the local live2d-psd-lint-mcp server. Checks canonical 7-part groups, _L/_R anatomical symmetry pairing, folder nesting depth, opacity and dimension hygiene, and outputs a deterministic 0-100 rig readiness score.
license: MIT
---

# Live2D PSD Lint

Use this skill when checking a Live2D Cubism character PSD layer manifest before rigging, auditing `_L`/`_R` symmetry pairs, or scoring rig readiness locally with zero external API keys and zero network calls.

## Installation

```bash
pip install live2d-psd-lint-mcp
```

Or run via `uvx`:

```bash
uvx live2d-psd-lint-mcp
```

## Available MCP Tools

1. **`lint_live2d_manifest`**: Validates a `layers` array against the canonical 7-part groups (`head`, `face`, `eyes`, `mouth`, `hair`, `body`, `accessories`), naming safety, duplicate names, folder nesting depth (`<= 4`), opacity/dimension hygiene, and `_L`/`_R` symmetry pairs.
2. **`check_symmetry_pairs`**: Matches anatomical `_L` and `_R` suffixes and reports paired layers alongside unpaired left or right layers.
3. **`score_rig_readiness`**: Returns a deterministic `0-100` readiness score, tier (`ready`, `needs_cleanup`, `incomplete`), errors, and warnings.

## Workflow

1. Export or assemble a JSON array of layer descriptors (`name`, `group`, `depth`, `width`, `height`, `opacity`).
2. Call `lint_live2d_manifest` to detect missing part groups, duplicate names, or invalid nesting depth.
3. Call `check_symmetry_pairs` to catch missing left or right counterparts (for example `Eye_L` without `Eye_R`).
4. Call `score_rig_readiness` and fix reported errors before moving into Live2D Cubism rigging.

## Companion Resources

- Web Studio for generating 2D character art on a clean white background, building 4-state PNGTuber sprites, and progressive Live2D PSD layer splitting with occlusion inpainting: https://makevtuber.com/
- Layer Splitter: https://makevtuber.com/live2d-layer-splitter
- Documentation: https://makevtuber.com/docs/langchain
- Sample 20-layer PSD: https://github.com/Peternil91/makevtuber-live2d-psd-samples
- Repository: https://github.com/Peternil91/live2d-psd-lint-mcp
