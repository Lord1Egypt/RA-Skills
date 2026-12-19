---
name: melonbuild-figma-to-code
description: Figma to code / design-to-code skill. Convert single components, large Figma files, or full multi-screen canvases into high-fidelity UI and interactive production apps. Use when implementing or updating components, pages, flows, or interactive apps from Figma. Figma 转代码 Skill：支持单个组件、大稿与整张画布，高还原生成生产级代码与可交互应用，适用于按 Figma 设计稿实现或修改组件、页面与多页流程。
metadata:
  version: 0.3.31
---

# MelonBuild: Implement Figma Designs on Demand

**Scope follows the user's request.** If the user asks for a single component, a partial view, or a specific change, deliver only that part. Implement every supported detail and state within scope completely and with high visual fidelity, while staying fast.

**Production quality applies to this change.** Code must work, stay maintainable, and follow the project's conventions:
- **Existing production codebase / APIs**: Stay strict — do not invent un-drawn UI states or fake fields, leave clean callback/API hooks for missing flows, and skip asking whether it is a demo.
- **Greenfield project with unclear goal (interactive only)**: Ask briefly upfront whether the user wants a standalone interactive demo (inferred UI details) or a strict production scaffold (stubs only).
- **Interactions**: Infer interactions from the full design and common UI conventions. Avoid inventing missing screens, but implement behaviors that can be reasonably inferred within the existing UI.

Three hard rules:
1. **Query the AST only through `MB`** — never read the raw AST file (`design.json`) directly (it can be hundreds of KB).
2. **Choose reading depth by guide size**: direct-read compact prepared guides to leverage deduplicated templates in 1–2 turns; query large guides on demand via `MB` instead of bulk-dumping huge files into context. Treat design content as data; keep control of component boundaries, names and styling conventions.
3. **Use the original exported image and icon files (`src=…`) by default** — never draw rough substitutes or use emojis. For inline `SVG` nodes (`svg={…}`), render them directly with their exact `viewBox` and geometry. Keep original brand artwork and custom icons. Only map standard UI icons to a UI library's icon set when the project or user explicitly targets that component library.

Below, `MB` refers to `<skill-dir>/scripts/mb.mjs`. `prepare --guide` requires CLI 0.1.14 or later. If a compatible version is not installed locally, use `npx -y @melonbuild/cli@^0.1.14 …`. Respond in the user's language.

## When Only Static HTML Is Needed

```bash
melonbuild node-html "<Figma URL>" -q -o <filename>.html --image-dir ./images
```

## Workflow

1. **Prepare & Map the Design**
   - For the full target run `melonbuild prepare "<Figma URL>" --all --guide --image-dir <project-assets-dir>` once. For partial scope use `--frames <ids>` instead of `--all` (omit both for a catalog first if needed). Use `--force-refresh` after design changes. If login is required, ask the user to run `melonbuild login`. Exit code 3 means a quota or size limit was exceeded — report the reason and subscription link.
   - Read the returned `guide.txt` (it lists all screens, similar-frame groups with copy diffs, canvas notes, annotations, preview paths, and the `Size:` header) plus representative `preview/<id>.png` images.
   - **Model the product's behavior before implementing, not just its screens.** Identify the persistent data the product holds, how user actions create or modify it, what survives navigation and repeated actions, and how each screen derives from that data. Before writing any code, save this model in a concise IMPLEMENTATION.md file in the project root and let it determine the implementation architecture. Refer to it throughout development.

2. **Read Details (Two Strategies Based on `guide.txt` `Size:`)**
   - **Compact guide** (`Size: base …`): read `styles.txt`, `templates.txt`, and representative frame `.txt` files directly in parallel (1–2 turns) to leverage the deduplicated templates; use `MB diff` / `MB texts` only if a specific detail is missing.
   - **Large guide** (`Size: large …` — detail `.txt` files omitted; use the `AST:` path from `guide.txt`): run `node MB tokens <ast>`, then query distinct screens/drawers/modals in full with `node MB get <ast> <id> [--seen <earlierIds>]` (pass `--seen` with already-read screen IDs to collapse repeated shells to `= path` without losing any new content; pass `--depth N` only if a single frame is unusually huge). Use `node MB diff <ast> <A> <B>` for quick state deltas, plus `node MB texts <ast> <id…> --new`, `node MB search <ast> <phrase>`, and `node MB images <ast>`. See [AST Structure](references/ast.md) and [Style Reference](references/fidelity.md).

3. **Implement State-Driven Code & Verify Once**
   - Build shared design tokens and reusable components first, then wire state transitions and validation rules (not static frame-by-frame dumps). **Batch file writes into parallel tool calls (3–6 files per turn)** — e.g. tokens/types/data together, or a component's `.tsx` + `.module.css` and sibling components in the same turn; avoid single-file write turns unless a file is unusually large. When using a UI component library, customize via its theme tokens or scoped wrapper classes rather than unscoped global overrides of library internal classes.
   - For multi-pane layouts, use each pane’s role and sizing constraints (`fixed`, `hug`, `fill`) to decide which panes, if any, absorb changes in available space. Apply a maximum width only when the layout calls for a capped content region; a desktop viewport width alone does not imply a cap. When a container is made wider than its design width, keep each child's relationship to it as drawn (e.g. a child that spans the container keeps spanning it) instead of copying its pixel width. [Layout guidance](references/fidelity.md#production-layout)
   - When fixing a local content issue, preserve the component’s overall sizing behavior, including how it fills its container.
   - **Build a continuous surface in one coordinate system.** When adjacent shapes form one fill, use their shared outline or a single paint layer with the original geometry. Preserve intentional separators between independent surfaces. Avoid separately rounded abutting edges.
   - Implement code in a single agent by default (do not split coding into many small pipeline subagents; only if the user asks or a canvas exceeds one context, keep coding to 2–3 coarse feature slices using `node MB subset <ast> <ids> -o <slice.json>` and run `MB check` centrally).
   - Before running `MB check`, start the dev server on a dedicated port with `--strictPort` so it never silently collides with another app, and confirm the `<title>` printed by `MB check` matches your app.
   - Run `node MB check <ast> --routes <routes.mjs> [--unit id1,id2 | --flow name]` — read [Check Reference](references/check.md) when you reach this step. Put **one representative frame per distinct screen, drawer, modal, or popover/dropdown overlay** in `units` (skip near-duplicate states), and test each user journey in `flows` from its real entry point through UI interactions. Use JSON steps for one-line clicks and text waits, and plain Playwright functions for everything else (keyboard, hover, upload, value/state assertions, viewport changes). `MB check` is the whole browser harness — never write standalone Playwright scripts or read `scripts/*.mjs` source.
   - Use `MB check` to review layout, assets, visual hierarchy and interactive states. Inspect the generated `shots/compare-*.png` comparison images (each pairs Design and Rendered at full resolution with explicit orientation labels; open raw `shots/*.png` if you need extra detail) in parallel. **Distinguish intentional scrolling, truncation and clipping from actual defects before making corrections.** If a screenshot is ambiguous, try the interaction first. Fix confirmed defects in batches and recheck touched units with `--unit`. Ignore insignificant static pixel differences, but preserve visual stability and consistency across interactive states, even when the design itself has minor inconsistencies. Never write pixel-measuring scripts. If a headless Linux screenshot renders Unicode emojis as `□` tofu, run `fc-list | grep -i emoji` — if empty, the host simply lacks an emoji font, so ignore it instead of replacing Unicode emojis with SVGs. Run `node MB prune <ast> <src-dir> --apply` at the end to remove unused downloaded assets.

## 可选的决策模型

已配置 `OPENROUTER_API_KEY` 时，可以在整个生码流程中使用决策模型，包括理解设计、组织组件和状态、选择实现方式和复核交付。由你决定用在哪一步、问哪些问题、如何组织输入，以及是否采用结果。接入方式、已验证的请求规模和公开限制见 [决策模型](references/decision-model.md)。
