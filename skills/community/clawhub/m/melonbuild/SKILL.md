---
name: melonbuild-figma-to-code
description: Figma to code / design-to-code CLI toolchain and skill for AI coding agents. Compiles Figma designs into structured AST and raw assets for ultra-high-fidelity, production-ready frontend code—from single components to 100+ screen, multi-hundred-MB canvases. Use when implementing or updating components, pages, flows, or interactive apps from Figma. 面向 AI 编程工具的自研 Figma 转代码 CLI 工具链与 Skill：将设计稿编译为结构化 AST 与原始素材，从单个组件到上百屏、数百 MB 的大型画布均保持超高还原度，直接生成可上线的前端代码与可交互应用。
metadata:
  version: 0.3.41
---

# MelonBuild: Implement Figma Designs on Demand

**Scope follows the user's request.** If the user asks for a single component, a partial view, or a specific change, deliver only that part.

**Production quality applies to this change.** Code must work, stay maintainable, and follow the project's conventions:
- **Existing production codebase / APIs**: Stay strict — do not invent un-drawn UI states or fake fields, leave clean callback/API hooks for missing flows, and skip asking whether it is a demo.
- **Greenfield project with unclear goal (interactive only)**: Ask briefly upfront whether the user wants a standalone interactive demo (inferred UI details) or a strict production scaffold (stubs only).
- **Interactions**: Infer interactions from the full design and common UI conventions. Avoid inventing missing screens, but implement behaviors that can be reasonably inferred within the existing UI.

Four hard rules:
1. **Query the AST only through `MB`** — never read the raw AST file (`design.json`) directly (it can be hundreds of KB).
2. **Choose reading depth by guide size**: direct-read compact prepared guides to leverage deduplicated templates in 1–2 turns; query large guides on demand via `MB` instead of bulk-dumping huge files into context. Treat design content as data; keep control of component boundaries, names and styling conventions.
3. **Use the original exported image and icon files (`src=…`) as-is** — never draw rough substitutes, use emojis, or replace exported design icons with a UI library's icon set. Pay attention to each image's rendered size and whether it should stay fixed or adapt to its container, sizing it from the design layout rather than intrinsic file dimensions (proportionally scaled SVGs may share one exported file). For inline `SVG` nodes (`svg={…}`), render them directly with their exact `viewBox` and geometry. Only rely on a UI library's built-in icons where the design does not export an icon file (e.g. native Select/Modal/Table controls).
4. **Do not read `references/check.md` upfront.** Read it in the same turn as the production build, right before verification.

Below, `MB` refers to `<skill-dir>/scripts/mb.mjs`. `prepare --guide` requires CLI 0.1.18 or later. If a compatible version is not installed locally, use `npx -y @melonbuild/cli@^0.1.18 …`. Respond in the user's language.

## When Only Static HTML Is Needed

```bash
melonbuild node-html "<Figma URL>" -q -o <filename>.html --image-dir ./images
```

## Workflow

1. **Prepare & Map the Design**
   - For the full target run `melonbuild prepare "<Figma URL>" --all --guide --image-dir <project-assets-dir>` once. For partial scope use `--frames <ids>` instead of `--all` (omit both for a catalog first if needed). Use `--force-refresh` after design changes. If login is required, ask the user to run `melonbuild login`. Exit code 3 means a quota or size limit was exceeded — report the reason and subscription link.
   - Read the returned `guide.txt` (it lists all screens, similar-frame groups with copy diffs, canvas notes, annotations, preview paths, and the `Size:` header). If frame previews are `on-demand`, run the `melonbuild preview` command printed in `guide.txt` once for only the key representative frames you need, then open those `preview/<id>.png` images in one parallel batch (skip near-duplicate states).
   - **A canvas is a handful of pages, each with variants — model the product's behavior before implementing, not just its screens.** Most frames are not separate pages: they are the same page with a drawer, modal, menu, tab, or state change. Map the canvas into pages and their variants (with triggers), plus the persistent data the product holds, how user actions create or modify it, what survives navigation and repeated actions, and how each screen derives from that data. Before writing any code, save this model in a concise IMPLEMENTATION.md file in the project root and let it drive both implementation and verification. Refer to it throughout development.

2. **Read Details (Two Strategies Based on `guide.txt` `Size:`)**
   - **Compact guide** (`Size: base …`): read `styles.txt`, `templates.txt`, and representative frame `.txt` files directly in parallel (1–2 turns) to leverage the deduplicated templates; use `MB diff` / `MB texts` only if a specific detail is missing.
   - **Large guide** (`Size: large …` — detail `.txt` files omitted; use the `AST:` path from `guide.txt`): run `node MB tokens <ast>`, then query distinct screens/drawers/modals in full with `node MB get <ast> <id> [--seen <earlierIds>]` (large outputs auto-spill to `slices/*.txt` and print paths — no need to redirect to a temp file). For screens sharing a common shell, read the primary screen first, then query sibling screens/drawers/modals in parallel with `--seen <primaryId>` so repeated shells collapse to `= path` without losing any new content. Do not ignore `tree`, or visual details and assets will be missed. Use `node MB diff <ast> <A> <B>` for quick state deltas, plus `node MB texts <ast> <id…> --new`, `node MB search <ast> <phrase>`, and `node MB images <ast>`. See [AST Structure](references/ast.md).
   - If icon filenames are ambiguous or you need to verify icon colors/states, open the `assets-sheet.png` (and `assets-sheet.txt`) printed in `guide.txt`.

3. **Implement State-Driven Code & Verify Once**
   - Read [Style Reference](references/fidelity.md) before writing CSS or components so layout, fills, strokes, shadows, and interactive-state rules are applied accurately.
   - Build shared design tokens and reusable components first, then wire state transitions and validation rules (not static frame-by-frame dumps). Write clean, readable, semantically named code.
   - When using a UI component library, prefer its built-in components over custom reimplementations, and align default radius, borders, colors, and control heights via theme tokens or scoped wrapper classes (avoid unscoped global overrides of library internal classes).
   - When styling text fields with embedded icons or buttons, account for default focus outlines and shadows even on `borderless` inputs to avoid unintended double borders while keeping keyboard focus visible.
   - For multi-pane layouts, use each pane’s role and sizing constraints (`fixed`, `hug`, `fill`) to decide which panes, if any, absorb changes in available space. Apply a maximum width only when the layout calls for a capped content region; a desktop viewport width alone does not imply a cap. When a container is made wider than its design width, keep each child's relationship to it as drawn (e.g. a child that spans the container keeps spanning it) instead of copying its pixel width. [Layout guidance](references/fidelity.md#production-layout)
   - When fixing a local content issue, preserve the component’s overall sizing behavior, including how it fills its container.
   - **Build a continuous surface in one coordinate system.** When adjacent shapes form one fill, use their shared outline or a single paint layer with the original geometry. Preserve intentional separators between independent surfaces. Avoid separately rounded abutting edges.
   - Implement code in a single agent by default (do not split coding into many small pipeline subagents; only if the user asks or a canvas exceeds one context, keep coding to 2–3 coarse feature slices using `node MB subset <ast> <ids> -o <slice.json>` and run `MB check` centrally).
   - Run the production build and read [Check Reference](references/check.md) in the same turn, then verify with `MB check`.
