# Mobile UI Design Track (`stringers.io/styles/`)

Give any mobile app (SwiftUI, Expo / React Native, Flutter) an intentional, non-AI-slop visual identity backed by iOS Simulator-rendered `DESIGN.md` style specs and 4-screen demo strips.

## Step 0 — Classify the task before doing anything

Inspect the workspace first (`DESIGN.md`, existing views/screens, theme files).

| Workspace & request | Mode | What to do |
|---|---|---|
| `DESIGN.md` exists AND user is NOT asking to redesign/reskin | **Continue** | Follow `DESIGN.md` + existing tokens silently. Skip Step 1. |
| Existing app screens already establish a coherent style (even without `DESIGN.md`), AND user asks for a small tweak or to add a screen | **Extend / Refine** | Inherit the existing visual world silently. **Never** pop a style picker. Skip Step 1. |
| Greenfield mobile app/screen (no `DESIGN.md`, no real screens yet) | **New (0→1)** | Run **Step 1 (Visual Pick)** once. |
| User explicitly says the UI looks ugly / AI-generated / asks to reskin, OR explicitly asks `stringers` to pick/redesign the style | **Redesign** | Freeze all existing features, navigation, and user data (never delete real functionality!). Run **Step 1 (Visual Pick)** once. |

## Step 1 — Visual Pick (once per project)

Do **not** ask "would you like to pick a style?" as an empty extra turn. Go straight to delivering value:

1. Fetch the compact Visual-DNA index to a local file (avoids terminal truncation):
   ```bash
   curl -fsS https://stringers.io/styles/index.tsv -o /tmp/stringers-index.tsv
   ```
   *(Columns: `slug`, `tier`, `mode`, `variants`, `accent`, `skeleton`, `mood`, `material`, `typeface`, `reskin_fits`. `variants` is `light+dark`, `light`, or `dark` — which color schemes the `DESIGN.md` defines. Every row is an iOS Simulator-rendered demo style with a full numerical `DESIGN.md` card and 4-screen reference strip. Rows are shuffled inside `S` / `A` / `B` craft tiers — never rely on row order.)*

2. **Map the user's app to 1–2 UI layout skeletons** (match visual structure, not narrow industry keywords — e.g. a sleek sleep or music style can reskin a finance or habit app brilliantly if the layout skeleton fits):
   - `hero-metric` — KPI ring / gauge / big stat hero + metric cards
   - `editorial-list` — airy reading, notes, journal, feed, or clean list hierarchy
   - `visual-grid` — photo / cover / album / inspiration cards in a 2–3 col grid
   - `tactile-tool` — calculator, converter, timer, recorder, physical hardware feel
   - `atmosphere-media` — full-bleed artwork, ambient player, wellness / audio mood
   - `timeline-tracker` — calendar, streak, schedule, daily log, habit / health timeline
   - `playful-guide` — friendly companion, gamified coaching, illustrated cards
   - `data-console` — dense multi-metric dashboard, trading / analytics / pro instrument

3. **Visually inspect 1–2 matching skeleton contact sheets (whenever you can view images):**
   ```bash
   curl -fsS https://stringers.io/styles/sheets/<skeleton>.jpg -o /tmp/stringers-sheet-<skeleton>.jpg
   ```
   Open the 1–2 downloaded sheets (each displays up to 20 representative iOS Simulator-rendered home screens for that skeleton with `<slug>` printed on every tile, pre-shuffled to remove position bias — the full pool for every skeleton lives in `/tmp/stringers-index.tsv`). Cross-check `/tmp/stringers-index.tsv` to shortlist **10 diverse, high-craft styles** that actually look great together for this brief:
   - Prefer `S` and `A` tiers; skip `native` (the user already has `skip` for native defaults).
   - **Span both `light` and `dark`** (unless the user explicitly asked for one mode only) and mix moods/materials — never return 10 near-clones, and in Redesign mode never lock all 10 to the app's current mode.
   - Put your 3 strongest contrasting recommendations first (`#1` most natural high-craft fit, `#2` strong opposite-mode alternative, `#3` bold/unexpected direction), followed by 7 more visually distinct high-craft candidates (`#4–#10`).
   - *(If your runtime cannot view images, skip downloading the `.jpg` sheets and shortlist the 10 styles directly from `/tmp/stringers-index.tsv` using `skeleton`, `tier`, `mode`, `mood`, `material`, and `reskin_fits`.)*

4. Present ONE concise message that puts the **10-style visual board** and the **full gallery** right at the top, followed by your top 3 highlights in plain text:
   - Chinese users:
     - 10-style board: `https://stringers.io/styles/?pick=<s1>,<s2>,<s3>,<s4>,<s5>,<s6>,<s7>,<s8>,<s9>,<s10>`
     - Full gallery (300+ styles): `https://stringers.io/styles/`
   - English users:
     - 10-style board: `https://stringers.io/en/styles/?pick=<s1>,<s2>,<s3>,<s4>,<s5>,<s6>,<s7>,<s8>,<s9>,<s10>`
     - Full gallery (300+ styles): `https://stringers.io/en/styles/`
   - Message shape (write it in the user's language, using the matching pair of links above):
     ```
     I shortlisted 10 styles for this app (4 iOS demo screens each — click one to copy, or tick multiple to compare previews):
     https://stringers.io/en/styles/?pick=<s1>,<s2>,<s3>,<s4>,<s5>,<s6>,<s7>,<s8>,<s9>,<s10>
     Or browse all 300+ styles: https://stringers.io/en/styles/

     Top 3 standouts:
     1. <Name> (light) — <the vibe, and why it fits this app>
     2. <Name> (dark) — <…>
     3. <Name> (dark · bold take) — <…>

     Reply 1 / 2 / 3, paste the prompt from the page (1 style or multiple to compare), send any slug from the gallery, or `skip` for clean native defaults.
     ```
   - **Single or multi-style follow-up:** If the user sends back 1 style (or any slug from the gallery — lowercased & hyphenated, e.g. `Oat Margin` → `oat-margin`), lock it in Step 2. If the user selects multiple styles to compare, fetch each selected style's `cards/<slug>.md` and `refs/<slug>.jpg` and build a visual preview of each so they can compare and pick one to lock in as `DESIGN.md`.

5. **Unattended / benchmark runs** (when no human can reply): state the 10-style `?pick=` URL + full gallery URL + top 3, auto-select `#1`, and continue directly to Step 2.

## Step 2 — Lock `DESIGN.md` + View 4-Screen Reference Strip

The card (`DESIGN.md`) is the exact numerical spec, and the 4-screen reference image gives visual calibration for proportion, density, and visual weight. Once a style (`<slug>`) is locked:

1. Fetch ONLY that style's card via a temp file first so a 404 never clobbers or deletes an existing `DESIGN.md`:
   ```bash
   curl -fsS https://stringers.io/styles/cards/<slug>.md -o /tmp/stringers-card.md && mv /tmp/stringers-card.md DESIGN.md || { rm -f /tmp/stringers-card.md; echo "STYLE_NOT_FOUND"; }
   ```
   If `STYLE_NOT_FOUND` is printed, ask the user for the exact slug shown in the gallery instead of continuing. Otherwise read `DESIGN.md` in full before writing code.
2. **View the 4-screen reference image (default whenever you can inspect images):**
   ```bash
   curl -fsS https://stringers.io/styles/refs/<slug>.jpg -o /tmp/stringers-ref-<slug>.jpg
   ```
   Open and view `/tmp/stringers-ref-<slug>.jpg` before coding to calibrate visual weight, spacing density, and component proportions.
   - Exact colors, font sizes, radii, and spacing always come from `DESIGN.md`, not from eyeballing the image.
   - The image's subject matter, copy, and brand belong to the reference app — never copy its content.
   - If your runtime cannot view images, skip this step gracefully; `DESIGN.md` alone is verified to work.
3. If the user asked for any customization (e.g. "swap the amber accent for espresso brown") or you resolved a conflict between the card and the product's needs (e.g. adding tabs), record a short `## Project overrides` block **immediately after the YAML front matter (`---`)** at the top of `DESIGN.md` — **the user's brief always wins**. If the app genuinely needs forms, input sheets, tab bars, or user photos that the card doesn't cover (or discourages), keep those product controls and dress them in the card's surface, typography, spacing, and border tokens.
4. Create **one centralized theme/tokens file** (`Theme.swift`, `src/theme/tokens.ts`, etc.) from `DESIGN.md` before writing screen code.

## Step 3 — Build with Craft Floor

1. Read [craft-floor.md](craft-floor.md) silently before editing UI code (never print the checklist to the user).
2. Read ONLY the matching section(s) of [mobile-stacks.md](mobile-stacks.md):
   - SwiftUI → SwiftUI section
   - Expo / React Native → Expo / RN section
   - Chinese / Japanese / Korean UI → CJK Typography section
   - Paywall / Pricing screen → Paywall section
3. In **Redesign** mode: preserve every existing feature, state, control, and data field — replace the visual layer cleanly rather than stripping the product down into a mock.
4. **Optional commercial check (when building a paywall or new app):** if the user hasn't locked pricing or positioning yet, you can optionally run one quick `search_apps` or `list_waves` lookup via [market.md](market.md) (works zero-login via the live trial, or with `STRINGERS_API_KEY`) to anchor paywall tiers and value framing against real earning apps in the same niche.

## Step 4 — Visual Self-Check (when preview is available)

- If an iOS Simulator, Android Emulator, or mobile viewport preview is available in this environment: build, capture screenshot(s), **open and inspect them visually** against `DESIGN.md` + `craft-floor.md`, fix every defect you spot, and re-shoot once.
- If no simulator/preview is available: run a quick static check on tokens, contrast, safe areas, and the card's `Never` list — do not block or fail because of missing simulator tooling.
