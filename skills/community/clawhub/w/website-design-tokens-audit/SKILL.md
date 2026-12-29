---
name: website-design-tokens-audit
description: Extract ComputedDesign tokens (theme, semantic color palette, typography, border radii, layout structure) alongside desktop and mobile screenshots from public websites using PageFacet.
---

# Website Design Tokens Audit Skill (PageFacet)

Use this skill when auditing a competitor landing page, reverse-engineering a public design system, or generating structured UI specs grounded in real rendered DOM styles.

## How to Run an Audit

1. Call `pagefacet_screenshot` (`POST /v1/screenshot`) with:
   ```json
   {
     "url": "https://example.com",
     "viewports": ["desktop", "mobile"],
     "full_page": false,
     "cost_budget": "0.0050",
     "privacy": "standard"
   }
   ```
2. Read the returned `design` (`ComputedDesign`) object:
   - `design.theme`: `"light"`, `"dark"`, or `"unknown"`
   - `design.colors`: semantic background, surface, primary text, muted text, and accent colors computed from the rendered DOM
   - `design.fonts`: active display, body, and monospace font stacks
   - `design.radii`: representative border-radius tokens
   - `design.layout`: navigation and hero layout geometry
3. Pair `design` with `screenshots[]` (signed desktop `1440x900` and mobile `390x844` image URLs) and `markdown` to produce an evidence-backed design and copy audit.
4. For multi-page audits (Home, Pricing, Features, About), call `pagefacet_site_dossier` with `depth: "basic"` (`$16.00/1K` / `160 cr`, 4 qualified direct pages) or `depth: "deep"` (`$5.00/1K/page`, up to 10 pages, paid packs).

## Pricing & Safety Notes

- Single viewport Screenshot + Markdown + ComputedDesign: `$3.00/1K` (`30 cr`).
- Dual PC + H5 Screenshot + Markdown + ComputedDesign: `$5.00/1K` (`50 cr`).
- Full-page capture add-on (up to `16,000px`): `+$1.00/1K` per delivered viewport (`+10 cr/vp`).
- All business failures and eligible 24-hour public cache hits bill `$0`.
