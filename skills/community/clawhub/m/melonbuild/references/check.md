# `MB check`

```bash
node MB check <ast> --routes <routes.mjs|routes.json> [--unit id1,id2] [--flow name1,name2] [--report <file>]
```

## How to verify

1. Serve the production build (e.g. `vite preview` or a static server for the built output) on a dedicated port with `--strictPort` so verification checks the actual bundled assets and paths rather than a dev server; rebuild before rechecking after fixes, and confirm the `<title>` printed by `MB check` matches your app.
2. Organize `units` by **page → variants**: put each distinct page as a key in `units` ([starting from data already in the target state](#starting-state-for-units)) and nest its drawers, modals, menus, and state variants under `variants` (skip near-duplicate states). `MB check` opens each page once, returns to its base state before each variant, and verifies interaction and screenshot together. Test multi-page user journeys in `flows` from their real entry point through UI interactions.
3. Put everything you need to check this round into one command; it schedules and retries internally.
4. Inspect the generated `shots/compare-*.png` images in parallel (open raw `shots/*.png` if you need extra detail) for layout, assets, visual hierarchy and interactive states. **Distinguish intentional scrolling, truncation and clipping from actual defects before making corrections**; if a screenshot is ambiguous, try the interaction first.
5. Fix confirmed defects in batches and recheck only what you touched with `--unit` and `--flow`. Ignore insignificant static pixel differences, but preserve visual stability and consistency across interactive states, even when the design itself has minor inconsistencies. Never write pixel-measuring scripts.
6. At the end, run `node MB prune <ast> <src-dir> --apply` to remove unused downloaded assets.

If a headless Linux screenshot renders Unicode emojis as `□` tofu, run `fc-list | grep -i emoji` — if empty, the host simply lacks an emoji font, so ignore it instead of replacing Unicode emojis with SVGs.

## What it does

`MB check` is the whole browser harness: it finds or installs Playwright and a browser, opens every unit at its design frame size (1× by default; set `scale` or `viewport` in the manifest/unit when checking a 2×/3× mobile design or custom size), waits for fonts, and captures full-resolution page screenshots into `shots/<id>.png` and, when a matching design preview exists, full-resolution comparison images into `shots/compare-<id>.png` with explicit orientation labels. The printed output lists the actual viewport used for every shot. It also runs your flows and checks widths. Do not write standalone Playwright scripts and do not read `scripts/*.mjs` source — everything below runs inside `check`.

The check fails on page script errors, failed steps and page-level horizontal overflow at `widths`.

When content looks cut off, exercise it first: for example, scroll a table to see whether partially visible columns become readable past pinned columns. Correct unintended content loss or unreachable controls. For visual review, use a fresh read-only reviewer with no inherited conversation when available. Pass only the matching design preview and full-size shot paths with frame IDs. Ask for coverage and visible discrepancies by frame, separating sample data and inconsistent design states from actionable defects. If isolation is unavailable, compare the images yourself. Verify findings against the relevant design details before editing. `--unit` and `--flow` limit the run to the named units (including individual variant IDs) and flows (widths are skipped) and can be combined in one command.

The manifest can live in any directory (e.g. `node MB workdir`); `shots/` are written next to it and matching frame previews are resolved automatically.

## Manifest

```js
// routes.mjs
export default {
  baseURL: 'http://localhost:5173',
  // optional, passed to Playwright as-is: locale, timezoneId, colorScheme, isMobile, hasTouch, deviceScaleFactor…
  context: {locale: 'zh-CN'},
  // optional, runs on every page before it opens a URL: API mocks, a fixed clock matching dates drawn in the design, login state
  setup: async ({page}) => { await page.clock.setFixedTime(new Date('2024-09-23T10:00:00')); },
  // pages → their variants (each page opens once; each variant resets to the page's base state before running)
  units: {
    '23:14': {
      url: '/#/cart',
      variants: {
        '35:98': [{click: 'Coupon'}, {see: 'Available coupons'}],
        '35:99': [{click: 'Remove'}],
      },
    },
  },
  // overflow check for every unit URL (and `pages`) at target device widths (e.g. [375] for mobile, [1280, 1440] for desktop)
  widths: [1280, 1440],
  flows: {
    'chat-submit': [
      {goto: '/'},
      async ({page}) => {
        const input = page.getByRole('textbox', {name: 'Message'});
        await input.fill('hello');
        await input.press('Enter');
        await page.getByText('Received').waitFor();
      },
      {click: 'Confirm'},
      async ({page, shot}) => {
        if (await page.getByLabel('Account').inputValue() !== '1234') throw new Error('account not prefilled');
        await page.getByRole('button', {name: 'Upload'}).click();
        await page.locator('input[type=file]').setInputFiles({name: 'proof.png', mimeType: 'image/png', buffer: Buffer.from('x')});
        await page.getByRole('listitem').first().hover();
        await shot('36:12');            // saves shots/36-12.png and, when frame 36:12 exists, shots/compare-36-12.png
        await page.setViewportSize({width: 375, height: 812});
        await shot('upload-375');
      },
    ],
    // a whole flow can also be one function
    'checkout': async ({page}) => { await page.goto('/#/cart'); /* … */ },
  },
};
```

A plain `routes.json` works the same way when every step is a JSON step (no `setup` or functions).

## Starting state for units

Each unit opens in a fresh browser context, so any steps before the target screen are repeated for every unit. Open the URL of a record already in the target state and add only the clicks that open the drawer, modal or menu. If there is no such record, prepare the state through the app's storage or store functions, then reload the page: after a hot update, a store module imported by the script can be a different instance from the one the app is using.

## Steps

Use a JSON step when one line says it; write a Playwright function for anything else — keyboard, hover, upload, reading values or states, viewport changes, delayed or failing responses. If a JSON step can't match an element, write a function instead — never change product markup to suit the checker. A function step receives `{page, shot}`; throw to fail. `page` already has `baseURL` (so `page.goto('/x')` works) and a 5-second default timeout. `shot(name)` saves `shots/<name>.png` and, when `name` matches a design frame, also builds the labeled `shots/compare-<name>.png` comparison image (Design + Rendered).

| JSON step | Action |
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
| `stub` + `status` / `json` / `body` | Intercept a URL pattern (e.g. `"**/api/orders"`) and return the given status and body; on a unit it is registered before the URL opens |
| `wait` | Wait for milliseconds (max 5000); prefer `see` / `notSee` |
| `shot` | Same as `shot(name)` above |

JSON steps act only on **visible** elements. Uncaught page script errors also fail a flow; failures report the step index, the step, the reason with Playwright's call log tail, and a screenshot of the page at the moment it failed (`shots/fail-<flow>.png`).

Playwright reuses an existing local installation first, otherwise installs into MelonBuild's global cache without touching project dependencies, and prefers locally installed Chrome / Edge. `--report <file>` saves full results as JSON.
