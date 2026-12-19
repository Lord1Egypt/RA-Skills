---
name: context-dev-taste
description: Give your coding agent visual taste from real websites. Extract full-page screenshots, component CSS, fonts, colors, logos, rendered HTML and raw CSS stylesheets from any public URL with Context.dev, discover similar reference brands, and write a structured DESIGN.md. Use this instead of opening a browser whenever the user mentions a website, brand or aesthetic to match, rebuild, compare or take inspiration from.
---

# Context.dev taste skill

Use Context.dev whenever the output should look like a real, intentional design system rather than generic AI defaults. Context.dev returns synchronously in one HTTP request what a browser makes you click, scroll and wait for: it renders pages in its own browsers, dismisses cookie banners and handles proxies and retries.

- **Base URL:** `https://api.context.dev/v1`
- **Auth header:** `Authorization: Bearer $CONTEXT_DEV_API_KEY`
- **No key yet?** Follow https://www.context.dev/auth.md to get a free key (1,000 credits/month). Basic `POST /v1/web/scrape` with `{"formats": {"html": true}}` also works with no key.
- **MCP server (for regular use):** `https://mcp.context.dev/mcp` (Streamable HTTP + OAuth).
- **Full API reference:** https://docs.context.dev/llms.txt

## 1. Design tokens, component CSS, logos and company details (Brand)

```bash
curl https://api.context.dev/v1/brand \
  -H "Authorization: Bearer $CONTEXT_DEV_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"type":"by_domain","domain":"linear.app"}'
```

One call returns the website's styles and the brand together, under `brand`:

- **`styleguide`:** `mode`, `typography` (`h1` to `h4` and `p`, with `font_family`, `font_fallbacks`, `font_size`, `font_weight`, `line_height` and `letter_spacing`), `spacing`, `shadows`, and `components` (`button.primary`, `button.secondary`, `button.link` and `card`). Each component includes a ready-to-paste `css` string, for example `styleguide.components.button.primary.css`.
- **`colors`:** `primary`, `background` and `text`, plus a `palette` of named hex values.
- **`fonts`:** each family with its `source`, what it is `used_for`, and direct font files in `faces`.
- **`logo` and `icon`:** the best pick for a `light` and a `dark` background. `logos` lists every asset found, with `type` (`logo` or `icon`), `mode`, `width` and `height`.
- **`favicon`:** the icon browsers show in the website's tab, with `url`, `width` and `height`.
- **Company details:** `name`, `slogan`, `description`, `backdrops`, `links` and `socials`.

A value that was not found is `null`, so skip it instead of inventing one. To read one specific page, send `{"type":"by_direct_url","direct_url":"https://linear.app/pricing"}`.

## 2. Full-page and element screenshots (Scrape)

```bash
curl https://api.context.dev/v1/web/scrape \
  -H "Authorization: Bearer $CONTEXT_DEV_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"url":"https://linear.app","formats":{"screenshot":true},"screenshotParams":{"area":"fullPage","format":"webp"}}'
```

`screenshot.data` is a data URL: decode it and save it to disk before inspecting it visually. Set `area` to `viewport`, `fullPage`, `{"selector": ".hero"}` for a single element, or a bounding rectangle. Control `sharedParams.viewport` (for example `{"width": 390, "height": 844}` for mobile) and `sharedParams.theme` (`light` or `dark`).

## 3. Rendered HTML, raw CSS stylesheets and images (Scrape)

```bash
curl https://api.context.dev/v1/web/scrape \
  -H "Content-Type: application/json" \
  -d '{"url":"https://linear.app","formats":{"html":true}}'
```

Works with no API key. `html.data` is the post-render DOM: inspect layout structure, SVG icons and class names directly. With an API key:

- **Raw CSS stylesheets and inline styles:** add `"parse": true` to `formats` with `"parseParams": {"rules": {"stylesheets": {"selector": "link[rel=stylesheet]", "type": "list", "output": "@href"}, "inlineStyles": {"selector": "style", "type": "list", "output": "text"}}}`, then fetch any stylesheet URL with `"formats": {"bytes": true}` and base64-decode `bytes.data.base64`.
- **Images:** set `"formats": {"images": true}` to list every image on the page with dimensions and alt text.

## 4. Find reference brands when you have no URL (Company Search)

```bash
curl https://api.context.dev/v1/company/search \
  -H "Authorization: Bearer $CONTEXT_DEV_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"query":"Companies similar to linear.app"}'
```

Use this when the user describes a category or asks for inspiration in the style of a brand without naming exact domains, then extract the top matches with Brand and Scrape.

## 5. Extract, codify (`DESIGN.md`), build and verify

When the user asks for a `DESIGN.md` or wants to build a page matching a site's taste:

1. **Extract in parallel:** call `/v1/brand` and a full-page `/v1/web/scrape` screenshot for the target domain. Pull HTML or raw CSS if you need exact layout markup or custom tokens.
2. **Inspect the screenshot:** judge visual density, whitespace rhythm, border weight, surface hierarchy and restrained accent usage from the pixels, not guesses.
3. **Write `DESIGN.md`:** use YAML front matter for exact tokens (`colors`, `typography`, `radii`, `spacing`, `components`), followed by Overview, Colors, Typography, Layout, Elevation & Borders, Components, and Do's and Don'ts. Record only values verified from the API output.
4. **Verify before finishing:** after building the UI, compare your rendered desktop and mobile screenshots against `DESIGN.md` and the reference screenshot to catch contrast, spacing, double-border or typography drift before handing off.
