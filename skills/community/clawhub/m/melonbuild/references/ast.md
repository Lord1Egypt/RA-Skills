# AST Structure

`node-ast` outputs compact JSON: `{name, fileKey, connectors?, nodes, templates, globalStyles}`. All queries go through `mb.mjs`; this document explains what its output means.

## Nodes

`{tag, id?, name?, text?, children?, ...props}`. `tag` is the uppercase Figma node type:

| tag | Meaning / Output |
|---|---|
| FRAME / GROUP / INSTANCE / COMPONENT | Container. Unnamed `FRAME` nodes are pure layout rows/columns — render as `<div>` following `layout`. |
| SECTION | Artboard / canvas section. Children of a large section are independent screens; a screen-sized `SECTION` is a single screen whose children are its UI regions (navbar, list, tab bar). |
| TEXT | Text node; content is in `text`. |
| RECTANGLE / ELLIPSE / LINE | Shape or decorative layer drawn with CSS. |
| IMAGE-SVG | Exported image leaf. Render with `<img src>` while keeping the outer wrapper box from the AST that handles layout or clipping. Fixed-size images use the node's `width` and `height`. Responsive images take their rendered size from the container/layout, with node dimensions providing the reference aspect ratio. Exported pixel dimensions depend on export scale (e.g. a 375×64 node may export as 750×128). |
| IMAGE-BG | Rotated, cropped, or blurred background image: outer container is `position: absolute; pointer-events: none`, and the inner `<img>` child carries `src` with its `layout` fields copied as-is. |
| MASK | Rare. Clipping primitive (`path` used for `clip-path`), not an image. |

**Inline node properties** (instance-level): `width`, `height`, `borderRadius`, `inset`, `locationRelativeToParent{x,y}` (`left`/`top` for absolute positioning), `marginLeft` / `marginTop` / `marginRight` / `marginBottom` (in-flow offsets or uneven spacing — emit as CSS `margin`), `opacity`, `rotate`, `matrix`, `strokeFit`, `scrollTop` / `scrollLeft`, `src`, `canvasXY` (canvas coordinates, only for laying out a full artboard; when a node is content-sized without explicit `width`/`height`, `canvasXY` also carries its design dimensions for determining screen width).

**Nodes with `opacity: 0`** are spacer boxes (often named `Spacing`). Keep them as elements rather than rewriting them into margins.

**Five style references**: `layout`, `fills`, `fontStyle`, `strokes`, and `effects` reference keys in `globalStyles`. In `mb show`, resolved `layout` properties are inlined directly on each node in `[...]` (e.g. `[row align=flex-start gap=8px pad="5px 0 0 16px" rel]`, passing through all non-default layout fields losslessly), while visual tokens (`fills`, `fontStyle`, `strokes`, `effects`) are printed in the trailing `styles:` section with `extends` already merged.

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

## `check`

The manifest maps representative unit IDs from `outline` to the URL that opens them — include **one representative frame per distinct screen or layout** rather than repeating near-duplicate `same screen` state variants (verify interactive transitions in `flows` instead). `check` opens each URL at the design width (automatically scaled for 2x / 3x designs), saves a full-page screenshot to `shots/<id>.png` next to the manifest, and creates a side-by-side comparison with the frame preview at `pairs/<id>.png` when available. Use `steps` to wait for content, click, or scroll before taking the screenshot. When mocking API responses, `stub` steps on a unit are registered before navigating to the URL.

```json
{
  "baseURL": "http://localhost:5173",
  "units": {
    "23:14": "/#/cart",
    "35:98": {"url": "/#/cart", "steps": [{"see": "Cart"}, {"click": "Coupon"}]}
  }
}
```

**Key flows and narrow viewports** go in the same manifest and run together with `check`:

```json
{
  "baseURL": "http://localhost:5173",
  "units": {"23:14": "/#/cart"},
  "widths": [320, 375, 430],
  "pages": ["/#/profile"],
  "flows": {
    "add-to-cart-and-checkout": [
      {"goto": "/#/goods/1"},
      {"click": "Add to Cart"},
      {"click": "Cart"},
      {"see": "Total"},
      {"fill": "Phone", "value": "13800138000"},
      {"check": "Agree to terms"},
      {"click": "Place Order"},
      {"url": "/pay"},
      {"reload": true},
      {"count": ".order-item", "is": 1}
    ]
  }
}
```

| Step | Action |
|---|---|
| `goto` | Navigate to a URL (relative to `baseURL`) |
| `click` | Click by exact visible accessible name (button, link, tab, checkbox, etc.), falling back to visible text; also supports selectors `css=…`, `text=…`, `role=…` |
| `fill` + `value` | Fill an input matched by label, placeholder, or accessible name |
| `check` | Check a checkbox |
| `see` / `notSee` | Wait for text to appear / disappear |
| `url` | Wait for the URL to contain this substring |
| `count` + `is` | Wait for the count of visible elements matching a selector |
| `reload` | Reload the page (to verify state persistence) |
| `scroll` | Scroll to `"bottom"` / `"top"`, or scroll an element matched by visible text or selector into view |
| `drag` + `dx` / `dy` | Drag by pixel delta from the target element's center (`drag: true` starts near the top of the viewport) |
| `stub` + `status` / `json` / `body` | Intercept a URL pattern (e.g. `"**/api/orders"`) in browser tests and return the given HTTP status and JSON/text body; place before the step that triggers the request |
| `wait` | Wait for milliseconds (max 5000); prefer `see` / `notSee` when waiting for UI text |
| `shot` | Save a screenshot of the current state to `shots/<name>.png` next to the manifest |

All steps operate only on **visible** elements with a 5-second timeout per step; uncaught page script errors also fail the flow. Failures report the step index, action, and reason. `widths` checks horizontal overflow for every URL in `units` and `pages` — list only the viewport widths required. Passing `--unit <id,...>` checks only the selected units and skips flows and width checks.

`check` only flags deterministic script-verifiable defects: broken images (image URLs that failed to load), page runtime errors, failed flow steps, and horizontal overflow at the specified widths. Visual fidelity is judged by inspecting the screenshots, not by the script.

Playwright reuses an existing local installation (found via `playwright`) first, and otherwise installs into MelonBuild's global cache without touching project dependencies; it prefers locally installed Chrome / Edge. Use `--unit <id>` to check one unit, and `--report <file>` to save full results.
