# Theming a Tauri 2 app (Tailwind v4, light + dark, multiple windows)

Use this when the app needs a polished look that follows the OS light/dark mode, or when one window (an overlay, HUD or prompter) must keep a fixed theme.

## Tailwind v4 setup

Install `tailwindcss` and `@tailwindcss/vite`, add `tailwindcss()` to the Vite plugins, and start `src/styles.css` with `@import "tailwindcss";`. v4 needs no `tailwind.config.js`, `postcss.config.js` or `autoprefixer`.

## Tokens: CSS variables, mapped once

Put every colour in an app-prefixed CSS variable: light values on `:root`, dark values on `.dark`. Then map the variables to Tailwind once with `@theme inline`, so `bg-surface` and `text-fg2` switch with the class and need no `dark:` variants:

```css
@import "tailwindcss";
@custom-variant dark (&:where(.dark, .dark *));

:root { --app-canvas: #f6f6f4; --app-surface: #fff; --app-fg: #1c1c1e; --app-fg2: #5f5f66;
        --app-line: rgba(0,0,0,.08); --app-accent: #d63c43; --app-on-accent: #fff; color-scheme: light; }
.dark { --app-canvas: #1f1f22; --app-surface: #28282c; --app-fg: #f2f2f4; --app-fg2: #a8a8b0;
        --app-line: rgba(255,255,255,.08); --app-accent: #ff6369; --app-on-accent: #2a080b; color-scheme: dark; }

@theme inline {
  --color-canvas: var(--app-canvas);   --color-surface: var(--app-surface);
  --color-fg: var(--app-fg);           --color-fg2: var(--app-fg2);
  --color-line: var(--app-line);       --color-accent: var(--app-accent);
  --color-on-accent: var(--app-on-accent);
  --radius-btn: 6px;  --radius-card: 10px;  --radius-modal: 14px;
  --text-body: 13px;  --text-body--line-height: 18px;
  --text-card: 15px;  --text-card--line-height: 20px;  --text-card--font-weight: 600;
}
```

- Use `inline`. Without it, utilities point at `--color-*`, which is resolved where it's declared (`:root`). A `.dark` scope anywhere below the root then never reaches them.
- Name the scale after its role (`text-body`, `text-helper`, `rounded-card`), not its size, so screens can't drift to one-off `text-sm`/`rounded-lg` values.
- In dark mode, the accent usually needs a lighter tint and a dark `on-accent` text colour for contrast. Don't reuse the light pair.
- After converting, grep for leftovers outside any deliberately fixed-theme window: `grep -rnE "white/|black/|emerald|amber|red-[0-9]|text-(sm|xs|lg)\b|rounded-(lg|xl)\b" src --include=*.tsx`

## Element resets go in `@layer base`, or they beat every utility

Tailwind v4 emits its utilities inside `@layer utilities`, and **an unlayered rule beats any layered rule**, whatever its specificity. A harmless-looking reset like this:

```css
button, input, select, textarea { font: inherit; color: inherit; }   /* unlayered: WRONG */
```

silently overrides `text-on-accent`, `text-helper` and `font-mono` on every button and input, and nothing errors. Wrap `html`/`body`/element resets in `@layer base { … }`, and component classes (`.field`, `.kbd`) in `@layer components { … }`. Leave a rule unlayered only when it must win, such as the `:focus-visible` ring.

When you move resets into a layer, re-check every screen: classes the reset used to mask take effect.

The unlayered `:focus-visible { box-shadow: … }` ring also beats `focus-visible:shadow-none` on elements that must not show it (a full-height editor textarea, a scroll container that takes focus). Use Tailwind's important modifier there: `focus-visible:shadow-none!`.

Verify with the computed style, not by eye: `getComputedStyle(button).color` must match the token.

## Bundled fonts

System fonts differ per OS and a font CDN breaks offline. Bundle the fonts as npm packages so Vite copies the `woff2` files into `dist`:

- Use the `@fontsource-variable/*` packages, which are OFL-licensed: `inter` for UI, `jetbrains-mono` for code and `source-serif-4` for serif text. Import the variable CSS once from a `fonts.ts` in `main.tsx`. For Inter and Source Serif 4, import `opsz.css` plus `opsz-italic.css`: the optical-size axis gives large text the tighter display cut and 13px UI text the roomier text cut, automatically. The family names carry a ` Variable` suffix (`"Inter Variable"`).
- Keep the stacks in one exported constant (`FONT_STACKS`), and mirror it in the `@theme` `--font-sans` / `--font-serif` / `--font-mono` tokens, with system fonts as the fallback.
- The full set of subsets is about 1.8 MB. Each window loads only the unicode ranges its text uses.
- **Re-measure when fonts load.** Anything that measures rendered text (scroll positions, word offsets, virtualized rows) may measure the fallback font first. Add a counter bumped by `document.fonts.ready` and `document.fonts` `loadingdone` to the layout key.
- Credit the fonts and the SIL Open Font License on the About page.
- Show a font picker's options in their own typeface. Give the segmented control's option type an optional `style` field.
- Check in the running app with `document.fonts.check('13px "Inter Variable"')`. A face that isn't used anywhere on the page yet reports `false` until something renders with it.

## Theme before first paint, per window

All windows load the same `index.html`, so pick the theme in an inline `<head>` script before React mounts. That avoids a white flash, and the script can read the Tauri window label. This replaces the simpler script in [`templates/vite-and-tsconfig.md`](templates/vite-and-tsconfig.md) when a window has a fixed theme; keep that one's `localStorage` check if the user can override the OS theme:

```html
<script>
  (function () {
    var label = window.__TAURI_INTERNALS__ && window.__TAURI_INTERNALS__.metadata.currentWindow.label;
    var root = document.documentElement;
    if (label === "overlay") root.classList.add("overlay-window", "dark");          // fixed theme
    else if (matchMedia("(prefers-color-scheme: dark)").matches) root.classList.add("dark");
  })();
</script>
```

Then keep following the OS in the window that should (`main.tsx`):

```ts
const q = matchMedia("(prefers-color-scheme: dark)");
const apply = () => document.documentElement.classList.toggle("dark", q.matches);
apply(); q.addEventListener("change", apply);
```

The transparent overlay must not get the canvas background: `html:not(.overlay-window) { background: var(--app-canvas); }`.

## Small layout traps

- **Don't put buttons inside a `<label>`.** A segmented control wrapped in a generic `<Field label>` component that renders `<label>` turns a click on the caption into a click on the first segment. Use a `<div>` with a caption span for button groups.
- **Settings pages that switch sections** shift sideways when one section scrolls and the next doesn't. Put `scrollbar-gutter: stable` (`[scrollbar-gutter:stable]`) on the scroll container.
- A dark app icon vanishes on a dark sidebar. Give it `dark:ring-1 dark:ring-line2`.
- A focus ring drawn outside an element is cut off by a parent with `overflow-hidden` or `overflow-y-auto`. Give the scrolling box a few pixels of padding, or draw the ring inside with a negative `outline-offset`. Tab through every dialog to see it.
- `showModal()` puts a dialog above everything, whatever the `z-index`. A message (toast) or menu outside it is covered and cannot be clicked. Draw it with a portal into the topmost open dialog, and keep a small list of the open ones.
- Escape in a menu inside a dialog closes the dialog too. Listen on `window` in the capture phase and stop the event there. Place the menu again with a `ResizeObserver` when its content changes.
- A dialog that React removes at once cannot animate out. On `close`, wait for `Promise.allSettled(dialog.getAnimations().map(a => a.finished))` and unmount it then. Without an animation (`prefers-reduced-motion`, tests) that is at once.
- Slim scrollbars with `::-webkit-scrollbar` look right on Windows and Linux. Leave macOS alone, where the system's own ones hide by themselves.
- `line-clamp-*` works through `display: -webkit-box`, so `block` or `flex` on the same element switches it off without a warning. In a button, put the clamp on a `<span>` inside. Look at it with a text that is really long.
- A `<dialog>` scrolls by itself. If its body scrolls too, there are two scrollbars in a small window. Let only one of them scroll.

## See-through overlay windows

For a transparent window (`"transparent": true`, plus `macOSPrivateApi` on macOS) whose background alpha the user controls:

- Let the alpha go to 0. A floor like 10% looks arbitrary, and "only the words" is what people asking for transparency usually want.
- Keep text readable over any screen by driving a CSS variable from the alpha. For example `--legibility = clamp((0.85 - alpha) / 0.6, 0, 1)`, set inline on the root, then scale a stacked dark `text-shadow` (1-2px outlines plus a soft 14px glow) by it. Raise dim secondary text and give chips a dark backing with the same variable. On a solid background everything looks exactly as before.
- Give the hover toolbar its own near-solid background, because it sits on whatever is behind the window.
- Put the control where the user is looking: a slider on the overlay's hover bar and keys (`[` / `]`), not only in Settings. Add an MCP or IPC setter if agents drive the app.

**Test legibility without capturing the real desktop**, which is often hidden from capture anyway when content protection is on. Over CDP, prepend a `position:fixed; inset:0; z-index:-1` element to the overlay's `<body>` that mimics a busy screen (light code editor, then dark), screenshot the overlay webview at 0% and around 25%, then remove it. Light backgrounds are the worst case for white prompter text.

## Verifying both themes

Drive the real app over CDP (see [`updater-and-e2e.md`](updater-and-e2e.md)). Toggle `document.documentElement.classList` between `dark` and light, screenshot each screen in both, and pick the window by its Tauri label (`window.__TAURI_INTERNALS__.metadata.currentWindow.label`) so overlay windows can be captured too. Skip screens that show secrets, such as access tokens.
