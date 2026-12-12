---
name: melonbuild-figma-to-code
description: Figma to code / design-to-code skill. Convert single components, large Figma files, or full multi-screen canvases into high-fidelity UI and interactive production apps. Use when implementing or updating components, pages, flows, or interactive apps from Figma. Figma 转代码 Skill：支持单个组件、大稿与整张画布，高还原生成生产级代码与可交互应用，适用于按 Figma 设计稿实现或修改组件、页面与多页流程。
metadata:
  version: 0.3.30
---

# MelonBuild: Implement Figma Designs on Demand

**Scope follows the user's request.** If the user asks for a single component, a partial view, or a specific change, deliver only that part. Implement every supported detail and state within scope completely and with high visual fidelity, while staying fast.

**Production quality applies to this change.** Code must work, stay maintainable, and follow the project's conventions:
- **Existing production codebase / APIs**: Stay strict — do not invent un-drawn UI states or fake fields, leave clean callback/API hooks for missing flows, and skip asking whether it is a demo.
- **Greenfield project with unclear goal (interactive only)**: Ask briefly upfront whether the user wants a standalone interactive demo (inferred UI details) or a strict production scaffold (stubs only).
- **Unspecified controls**: Only wire behavior that is drawn in the design, present in the codebase, or an unambiguous native browser capability (e.g., file input). Wire real UI navigation for screens, modals, and forms that belong to a flow while keeping genuinely independent entry points as separate routes. For controls with no drawn destination or clear behavior, expose a clean callback hook and show a brief status notice (e.g., toast or alert) when triggered — never fabricate or mis-wire an unrelated action. List any un-drawn design gaps in the final summary.

Three hard rules:
1. **Query the AST only through `MB`** — never read the raw AST file directly (it can be hundreds of KB).
2. **Trust the AST — do not bulk-open `preview/*.png` before coding.** Unlike raw Figma API dumps, MelonBuild's AST is pre-compiled: CSS-ready layout (flex/grid, padding, gap, sizing) and resolved styles, deduplicated component templates, state groups, exact copy, and exported assets are already extracted and authoritative via `MB outline`, `MB tokens`, `MB show`, and `MB diff`. Every image opened early stays in context and multiplies token cost and latency across all remaining steps: open `overview.png` once for canvas scope, and open a single frame preview only when `MB show` still leaves genuine visual ambiguity; save routine visual inspection for `MB check` `pairs/` after implementation.
3. **Use the original exported image and icon files from the AST by default** — never draw rough substitute SVGs or use emojis. Only map standard UI icons to a UI library's icon set when the project or user explicitly targets that component library.

Below, `MB` refers to `<skill-dir>/scripts/mb.mjs`. `prepare` requires CLI 0.1.9 or later. If a compatible version is not installed locally, use `npx -y @melonbuild/cli@^0.1.9 …`. Respond in the user's language.

## When Only Static HTML Is Needed

```bash
melonbuild node-html "<Figma URL>" -q -o <filename>.html --image-dir ./images
```

## Workflow

1. **Prepare Design Data**
   ```bash
   melonbuild prepare "<Figma URL>"
   melonbuild prepare "<Figma URL>" --frames 1:608,1:3380 --image-dir <project-assets-dir>  # partial scope: only frames needed for the task (skip unrelated/deprecated frames)
   melonbuild prepare "<Figma URL>" --all --image-dir <project-assets-dir>                  # full canvas/section scope
   ```
   - The first command returns the frame catalog and `overview.png` (single-frame URLs prepare directly).
   - The second command reuses the local AST to prepare selected frames and download assets. In the output JSON, `ast` is the AST query path, `imageMap` maps node IDs to local asset files, and `frames[].preview` is an optional visual reference for `MB check` pairs or rare ambiguity. Pass `--force-refresh` after design changes.
   - If login is required, ask the user to run `melonbuild login`. Exit code `3` means a quota or size limit was exceeded — report the reason and subscription link.

2. **Extract Structure & Tokens Before Coding**
   - Run `node MB outline <ast> && node MB tokens <ast>` in one command, then batch core shells, cards, forms, and modals in as few `node MB show <ast> <id-or-component…> [--depth N] [--expand]` calls as possible (avoid one-by-one queries), and use `node MB diff <ast> <A> <B>` for state variants. Use `sourceAst` for frames outside the prepared subset. See [AST Structure](references/ast.md) and [Style Reference](references/fidelity.md) for field details.

3. **Implement State-Driven Code & Verify Once**
   - Build shared design tokens and reusable components first, then wire state transitions and validation rules (not static frame-by-frame dumps).
   - Work in a single agent by default. Only if the user asks for subagents or a canvas exceeds one context, keep it to 2–3 coarse feature slices (never many tiny pipeline subagents), cut each slice with `node MB subset <ast> <ids> -o <slice.json>` instead of hand-writing a long spec, pass only that slice and the component contract, and instruct subagents not to bulk-read preview images, write pixel-measuring scripts, or launch browsers — run `MB check` centrally in the main agent.
   - Before running `MB check`, start the dev server on a dedicated port with `--strictPort` so it never silently collides with another app, and confirm the `<title>` printed by `MB check` matches your app.
   - Run `node MB check <ast> --routes <routes.json> [--unit id1,id2]` with a minimal manifest (full step reference in `references/ast.md`). Put only **one representative frame per distinct screen or layout** in `units` (skip near-duplicate `same screen` variants from `outline`), and test each user journey in `flows` from its real entry point through UI interactions:
     ```json
     { "baseURL": "http://localhost:<port>", "units": { "<frame-id>": "/", "<state-id>": { "url": "/", "steps": [{"click": "Submit"}, {"see": "Done"}] } }, "widths": [375, 1280], "flows": { "main": [{"goto": "/"}, {"click": "Next"}, {"see": "OK"}] } }
     ```
   - Use `MB check` to verify what actually matters: missing/misaligned sections, clipping or overflow, broken or wrong assets, visual hierarchy (colors/typography/borders), and real interactive/expanded states — inspect the generated `pairs/`, fix real defects in batches, recheck touched units with `--unit`, and ignore 1–4px font/pixel micro-diffs (never write pixel-measuring scripts). If a headless Linux screenshot renders Unicode emojis as `□` tofu, run `fc-list | grep -i emoji` — if empty, the host simply lacks an emoji font, so ignore it instead of replacing Unicode emojis with SVGs. Run `node MB prune <ast> <src-dir> --apply` at the end to remove unused downloaded assets.

## 可选的决策模型

已配置 `OPENROUTER_API_KEY` 时，可以在整个生码流程中使用决策模型，包括理解设计、组织组件和状态、选择实现方式和复核交付。由你决定用在哪一步、问哪些问题、如何组织输入，以及是否采用结果。接入方式、已验证的请求规模和公开限制见 [决策模型](references/decision-model.md)。
