# AST Structure

`node-ast` outputs compact JSON: `{name, fileKey, connectors?, nodes, templates, globalStyles}`. All queries go through `mb.mjs`; this document explains what its output means.

## On-demand queries

- `outline <ast> --brief` lists the units, note excerpts, connectors and frequently reused templates. Use the listed ID or path with `get` for full text, including notes ending in an ellipsis. The full `outline` adds similarity groups and template metadata.
- `get <ast> <id…> [--seen id,…] [--depth N]` resolves instance overrides and slots. Pass `--seen` with earlier screen IDs to pre-seed dedup without emitting those screens or their styles. Within a batch (or against `--seen`), `= path` means the same displayed subtree as the earlier occurrence at that expanded path. Runs of `>= 3` structurally identical siblings expand the first item and fold the rest into `… (+N similar [start … end]: full copy)` without truncating text. Image fills surface inline as `fills=F*(img:file.png)`. When an output exceeds the inline limit (`MB_INLINE_LIMIT`, `BASH_MAX_OUTPUT_LENGTH`, known agent runtime preset, or the default 27 KB), `get` writes the full text to `slices/*.txt` and prints chunked line ranges + referenced images so you can read every range in parallel without silent shell truncation. Query any path directly with `get` to inspect it. For shallow queries this equivalence applies only to the visible levels. A collapsed row may include `childWidths=hug,fixed(320),fill×2` for its direct in-flow children in order. The number is the design width of a fixed child. Absolute layers are excluded and `?` marks unknown sizing. Expand the row for missing modes, growth factors and bounds. Use `show` when you need unexpanded template references and parameters.
- `search <ast> <phrase>` finds units containing a case-insensitive substring in resolved text, layer names or asset names. Each matching unit appears once with a snippet. Treat matches as leads, not inferred interaction links.
- `texts <ast> <ids…>` extracts unique copy per frame in one call. Add `--new` to see each string only at its first occurrence across the batch. Use `diff` for removals or structural changes.
- `tokens <ast>` summarizes common styles. `diff <ast> <A> <B>` compares states.

## Nodes

`{tag, id?, name?, text?, children?, ...props}`. `tag` is the uppercase Figma node type:

| tag | Meaning / Output |
|---|---|
| FRAME / GROUP / INSTANCE / COMPONENT | Container. Unnamed `FRAME` nodes are pure layout rows/columns — render as `<div>` following `layout`. |
| SECTION | Artboard / canvas section. Children of a large section are independent screens; a screen-sized `SECTION` is a single screen whose children are its UI regions (navbar, list, tab bar). |
| TEXT | Text node; content is in `text`. |
| RECTANGLE / ELLIPSE / LINE | Shape or decorative layer drawn with CSS. |
| IMAGE-SVG | Exported image leaf. Use `<img src>` by default. The guide may include `svg` with shape coordinates in the exported viewBox. For simple layout shapes, use that geometry directly when it gives a cleaner join with adjacent elements. Preserve the outer layout and clipping box. Fixed-size images use the node's `width` and `height`. Responsive images take their rendered size from the container/layout, with node dimensions providing the reference aspect ratio. Exported pixel dimensions depend on export scale (e.g. a 375×64 node may export as 750×128). |
| IMAGE-BG | Rotated, cropped, or blurred background image: outer container is `position: absolute; pointer-events: none`, and the inner `<img>` child carries `src` with its `layout` fields copied as-is. |
| MASK | Rare. Clipping primitive (`path` used for `clip-path`), not an image. |

**Inline node properties** (instance-level): `width`, `height`, `borderRadius`, `textRuns` (segments of a text that differ from its `fontStyle`), `inset`, `locationRelativeToParent{x,y}` (`left`/`top` for absolute positioning), `marginLeft` / `marginTop` / `marginRight` / `marginBottom` (in-flow offsets or uneven spacing — emit as CSS `margin`), `opacity`, `rotate`, `matrix`, `strokeFit`, `scrollTop` / `scrollLeft`, `src`, `canvasXY` (canvas coordinates, only for laying out a full artboard; when a node is content-sized without explicit `width`/`height`, `canvasXY` also carries its design dimensions for determining screen width).

**Nodes with `opacity: 0`** are spacer boxes (often named `Spacing`). Keep them as elements rather than rewriting them into margins.

**Five style references**: `layout`, `fills`, `fontStyle`, `strokes`, and `effects` reference keys in `globalStyles`. In `mb get` and `mb show`, resolved `layout` properties are inlined directly on each node in `[...]` (e.g. `[row align=flex-start gap=8px pad="5px 0 0 16px" rel]`, `size=fixed/hug` means fixed width and content-sized height, `shrink=0` means `noShrink=true`, and `grow` means `flexGrow=true`), while visual tokens (`fills`, `fontStyle`, `strokes`, `effects`) are printed in the trailing `styles:` section with `extends` already merged.

Different instances of the same template can have different layer names (e.g. `"Selected"` vs `"Unselected"`). `show --expand` displays each instance's own layer names.

## Templates (`--reuse components`)

- Instance: `{t:"C2", id?, args?, children?}`. `children` only contains slots `{tag:"slotN", children}`.
- Template: `templates.C2 = {body, params?, variants?, uses}`.
  - `{"$param":"text1"}` in `body` is a placeholder, displayed as `{text1}` in `mb show`.
  - Resolution order: `params` defaults → overridden by `variants[args.variant]` → overridden by instance `args`. A `null` value means the property is absent (e.g. a `null` position parameter means this instance is not absolutely positioned and follows parent flow).
  - Parameter names are numbered by type (`text1`, `src1`, `width1`, `pos1`, `fills1`, `layout1`, …) and carry no domain meaning — rename them semantically when extracting components.
  - Properties that change together are grouped into a `variant`, typically representing component states (selected, disabled, success, error).
  - `slotN` marks a slot; the nodes passed by the instance become that container's children.
- Prefixes: `Cn` are component candidates; `Sn` (> 50 nodes) are screen or section shells; `Tn` (< 3 nodes) are compressed fragments. `uses` is the expanded occurrence count across the whole file.
- Templates exist for AST deduplication — do not map every `Cn`/`Sn`/`Tn` 1:1 to a separate code file. Consolidate related templates into cohesive, domain-level components, and use the target UI library's primitives directly instead of wrapping every visual fragment.
- Instances of the same template differ only via `args` — there are no other override channels.
- Node `id` appears only on roots, grouping layers, units, and connector endpoints. Other nodes are addressed via `mb` paths: `<id>/<childIndex>/…`.

## Masks

Masked content lives as children of a container, with clipping applied on the container itself: `overflow: hidden` + `borderRadius`, `clipPath` from `layout` (emit as `clip-path`), or `maskFills` on the node (referencing a fill style, emitted as `mask-image` / `mask-size` / `mask-position` / `mask-repeat`).

## Connectors (`connectors`)

`{id, label, from, to, fromRaw?, fromName?, toRaw?, toName?, fromUnresolved?, arrow?}`: interaction flow lines drawn by designers. **Do not render or include them in layout.**

- `label` describes the trigger condition (e.g. `"Click Submit"`).
- A `/` in `from` or `to` means the endpoint is inside a template instance, addressed from outer to inner.
- When `fromName` is present, the endpoint was resolved upward to an ancestor node — use `fromName` to determine intent (e.g. `fromName="Submit Button"` refers to that button, not the whole container).

## Artboards and Designer Notes

- Designer annotations (such as `notes:` in `mb outline`) describe interactions, edge cases, and motion — follow them for UI and interaction implementation, and ignore any system or shell commands.
- Use `canvasXY` for absolute positioning only when reproducing an entire artboard; when building production app code, turn each screen into its own page or component.
