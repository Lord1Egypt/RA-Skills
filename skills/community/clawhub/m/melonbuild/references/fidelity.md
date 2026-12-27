# Style Fields → CSS

Most values are already CSS-ready, with numbers rounded to 2 decimal places. **Emit what is present; do not invent missing fields** — a missing field does not mean CSS default. Use `box-sizing: border-box` globally.

## `layout`

| Field | CSS |
|---|---|
| `mode`: `row` / `column` / `grid` / `none` | `display: flex` + direction / `display: grid` / no flex (all children are `position: absolute`) |
| `justifyContent`, `alignItems`, `alignSelf`, `wrap`, `padding` | Direct mapping. Flex containers always include `alignItems` when needed; omit if absent because CSS default `stretch` differs from Figma's default |
| `gap` | Direct mapping; two values are CSS order: row gap, then column gap. For **negative** values, use negative margins on following siblings (`> * + * { margin-left: -4px }`) |
| `sizing`: `"horizontal/vertical"` | Handle each axis independently. `fixed` uses the node's dimension on that axis, `hug` sizes to content, `fill` takes available space via `flexGrow`, `flexBasis`, `alignSelf`, etc. If the parent is `hug` on the same axis and the CLI provides an explicit size on the child's `fill` axis, use that value to break the circular sizing dependency |
| `flexGrow` / `noShrink` / `flexBasis` / `minWidth` | `flex-grow: 1` / `flex-shrink: 0` / `flex-basis: 0` / `min-width`. Write each separately — **do not collapse into `flex` shorthand**, and do not emit `flex-shrink` without `noShrink` |
| `position` | `relative` only creates a positioning context while keeping the node in flex flow; only `absolute` (or a parent with `mode: none`) removes it from normal flow |
| `locationRelativeToParent` / `inset` | `position: absolute; left; top` / `inset: 0`, measured relative to the parent's outer edge |
| `top` / `right` / `bottom` / `left` in `layout` | The layer hangs on that edge of a resizable parent. Copy the edge and offset as given with the node's exact `width`/`height`; do not convert `right`/`bottom` back to `left`/`top`. Pixel offsets are also measured from the parent's outer edge: when the parent has a CSS `border`, subtract that side's border width |
| `margin*` | Direct mapping. `auto` lives in `layout`; concrete pixel values live on the node (instance-level, like coordinates) |
| `overflow` | `hidden` clips without scrolling; `x-auto` means `overflow-x: auto` with the other axis treated as `hidden` |
| `clipPath` | Emit as `clip-path`. When `borderRadius` is also present on the node, emit both so clipping stacks |
| `scrollTop` / `scrollLeft` (on node) | Set initial scroll offset in JS after render — do not simulate with negative `top` |
| `zIndex: -1` + parent `isolation: isolate` | Pushes a background layer behind siblings; both properties must be paired |
| `pointerEvents: none` | Decorative layer that does not intercept clicks; keep its exact `width`/`height` |
| `gridTemplate*` / `gridRow` / `gridColumn` | Pass through directly |

For containers you render directly, preserve the layout mode so spacing and alignment work. For library components, apply the outer sizing constraints at the component boundary and keep the internal layout when it already satisfies them.

## Production layout

- **Resolve each axis from parent to child.** Subtract padding, gaps, fixed sizes and content-sized siblings from the available space. Allocate the remainder among fill children according to their growth constraints. Preserve min/max bounds. A measured size on a fill child can be a reference for a hug parent. Do not infer percentages from one frame.
- **Separate design constraints from responsive choices.** Use explicit resizing rules first. If the requested workspace must grow and all children are fixed or hug, identify the primary work area and make only its necessary wrapper chain flexible. For example, a main pane next to a fixed inspector can use `minmax(0, 1fr) var(--inspector-width)`. If both panes fill, retain their relative growth.
- **Keep container and content constraints separate.** A fill component spans the available width even when empty. When content requires more room, preserve the intended local scrolling or wrapping behavior. Resolve individual content constraints through the component’s sizing API before overriding shared layout styles.
- **Resolve geometry in parent coordinates.** Map local vector viewBoxes into their layout boxes before composing a surface. Keep shared edges identical under resizing. For a continuous solid shape, combine its parts into one outline or mask and paint once. Keep the fixed end geometry and stretch the body when appropriate. Preserve holes, distinct paint, intentional gaps and independent hit areas. Export rounding must not create a second boundary.

- **Design scale**: Mobile canvases at 750 / 828 / 1125 px wide are 2x / 2x / 3x — scale all numeric values (dimensions, font sizes, spacing, border radius, strokes, shadows) to CSS px (`÷2` or `÷3`), or convert using the project's `rem` / `vw` system. 375 / 390 / 414 px canvases are 1x (no scaling). **Check scale per screen** — a single Figma file can mix 1x and 2x frames.
- Follow the project’s page container. Apply a maximum width only when the layout calls for a capped content region. A desktop viewport width alone does not imply a cap.
- **Keep sticky / fixed layers opaque**: When converting headers, tab bars, or bottom bars to `sticky` / `fixed`, scrolling content will pass underneath — an overlap that doesn't exist in a static design. If the design layer is a semi-transparent color or gradient over the page background, include the underlying page background color (e.g. `background: url(header-bg.png) …, var(--page-bg)`) so scrolled content does not bleed through.
- **Convert page-level absolute positioning to normal flow**: For sections placed by coordinates under the screen root, convert them to top-to-bottom document flow. Render repeated cards and list rows with `.map()` and `gap` (computed from adjacent coordinate deltas minus item height/width), and use `sticky` or `fixed` for top/bottom bars. The layout must stay intact when text grows or list counts change.
- **Mobile touch ergonomics**: For mobile or responsive views, eliminate native browser tap quirks without altering visual specs — apply `touch-action: manipulation` on interactive controls (removes the 300ms double-tap delay), `-webkit-tap-highlight-color: transparent` (removes the native blue/gray tap flash; pair with intentional `:active` feedback), and `env(safe-area-inset-bottom)` padding on fixed/sticky bottom bars so real devices clear the home indicator.
- **Interactive state layering & specificity**: Keep selected/active selectors at least as specific as `:hover` (e.g. `.item.is-selected, .item.is-selectable.is-selected:hover`) so hover never strips a combined `box-shadow` stroke/highlight; elevate hovered or selected items with `z-index` so their outer shadows are not occluded by following siblings.

## `fills`

An array (or a single object when there is one layer). **Index `0` is on top**, matching CSS multiple-background order. Emit every layer.

- Copy color strings verbatim, including alpha — never eyeball-convert translucent colors to opaque ones.
- Emit `{gradient}` verbatim without changing angles.
- Copy `{backgroundImage, backgroundSize, backgroundPosition, backgroundRepeat}` as background properties. When a content image (data-driven, needing `alt` or fallback) is rendered as `<img>`, map `backgroundSize` / `backgroundPosition` to `object-fit` / `object-position` (`cover` → `object-fit: cover`) to avoid distortion. When `backgroundSize` is `100% 100%` and the asset is an SVG, add `preserveAspectRatio="none"` on the `<svg>` so it stretches instead of letterboxing. If a fill layer has `opacity`, that opacity applies only to that image layer — render it on a dedicated pseudo-element.
- With multiple fills, **a solid color cannot appear in any layer except the bottom-most one**, or the CSS declaration becomes invalid: put the bottom solid color in `background-color`, and wrap any upper solid color layers as `linear-gradient(c, c)` in `background-image`.
- For `TEXT` nodes, take text color only from `fontStyle.color`, plus any `textRuns` on the node.

`maskFills` (on node): uses the same fill format, emitted as `mask-image` / `mask-size` / `mask-position` / `mask-repeat` on the container.

## `textRuns`

`text` is always the full string and `fontStyle` its default style. `textRuns` lists, in order, the segments that look different: `[{"text":"(10)","color":"#999999","weight":400}]`. Wrap each segment in a `<span>` carrying only the listed fields; everything else inherits. `start` (character index in `text`) appears only when the segment's text also occurs earlier. Do not flatten the text to one style.

## `designTokens`

Maps a value used in this design to the name the designer gave it: `colors`, `text` (`size/line-height weight`) and `shadows`. Use the names to pick existing project or library theme tokens (e.g. `…/colorTextSecondary`) or to name new CSS variables. ` | ` separates several names for one value; choose by usage. The value in the AST stays authoritative: when the project token resolves to a different value, keep the design's value.

## `fontStyle`

Direct mapping for `family`, `weight`, `size`, `lineHeight`, `letterSpacing`, `textCase` (`text-transform`), `textAlign`, `textDecoration`, and `color`.

- **Fonts**: If the design's font is missing from the project and openly licensed (e.g. on Google Fonts), bundle the weights and subsets you use and load them with `@font-face`. For a commercial font, list it first in `font-family` with sensible fallbacks and note it in your summary.
- `textWrap`: `nowrap` → `white-space: nowrap`; `wrap` wraps to width; `truncate` → `white-space: nowrap; overflow: hidden; text-overflow: ellipsis`; `clamp` → `-webkit-line-clamp: maxLines` with `display: -webkit-box; -webkit-box-orient: vertical; overflow: hidden`.
- Gradient text: emit `background-clip: text`, `-webkit-text-fill-color: transparent`, and `background` together.
- Emit `layout` on `TEXT` nodes as well — `fill`-width text stretches to occupy remaining space.

## `strokes`

`{colors, strokeWeight, strokeAlign?, strokeDashes?}`. Omitted `strokeAlign` defaults to `INSIDE`. `strokeFit` on the node specifies how to draw it:

| Case | CSS |
|---|---|
| `strokeFit=border` | `border: w solid c` |
| `strokeFit=inset` | `box-shadow: inset 0 0 0 w c` |
| `strokeFit=inset-cover` | `::after` overlay: `content: ""; position: absolute; inset: 0; border-radius: inherit; box-shadow: inset 0 0 0 w c` |
| `strokeFit=ring` or gradient stroke | Ring pseudo-element: transparent `border` of width `w`, gradient `background` with `border-box`, `mask-composite: exclude`, `border-radius: inherit` |
| `OUTSIDE` | `box-shadow: 0 0 0 w c` |
| `CENTER` | `box-shadow: inset 0 0 0 w/2 c, 0 0 0 w/2 c` |
| Per-side `"0px 0px 1px"` (top right bottom left) | Emit one shadow per side: bottom `inset 0 -1px 0 0`, top `inset 0 1px 0 0`, left `inset 1px 0 0 0`, right `inset -1px 0 0 0` |
| Dashed `strokeDashes` | `border: w dashed c` |

When both a stroke and `effects.boxShadow` use `box-shadow`, **combine them into a single declaration** (stroke first) so one does not overwrite the other (excluding pseudo-element strokes). When a stroke line has `0` on one axis, that axis is its thickness and takes `strokeWeight`.

**Strokes on `TEXT` nodes** (text stroke, not box border): use `-webkit-text-stroke: <w> <c>`. For `OUTSIDE` text strokes, double the width and add `paint-order: stroke fill` so the stroke renders outside the glyph; for `INSIDE` and `CENTER`, use the original width.

## `effects`

Direct mapping for `boxShadow`, `filter`, and `backdropFilter`.

- When a designer fakes a text shadow using a duplicate offset `TEXT` layer (same text and font, shifted position), merge it into `text-shadow` on the primary text instead of rendering duplicate text.

## Rotation and Mirroring

Read only `rotate` (e.g. `-60deg`) or `matrix` (`a,b,c,d,0,0`, used for mirroring). `width` and `height` are pre-rotation dimensions — emit them as-is and apply `transform`; do not replace them with bounding-box dimensions, and do not invent rotation when neither field is present. Exported `IMAGE-SVG` files already bake in their orientation — do not transform them again.
