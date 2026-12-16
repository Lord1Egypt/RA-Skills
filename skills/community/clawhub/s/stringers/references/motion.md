# Mobile Motion Track (`stringers.io/motion/`)

Use this track when the user wants to add, upgrade, or prototype **on-device 60fps mobile animations, micro-interactions, spring physics, gesture drawers, celebratory feedback, 3D card tilts, kinetic typography, shader materials, or living AI orbs** in **SwiftUI** or **Expo / React Native**.

All 100 motions in this library are brand-neutral, single-file, on-device 60fps implementations (**82 signature + 18 essential**; **100 SwiftUI + 97 Expo**; **66 interactive playable**), verified on real devices and available **100% free with zero login**.

## Step 1 — Fetch the compact Motion Index (zero login)

Download the full 100-motion catalog (~21KB TSV) to a temp file so terminal output is never truncated:

```bash
curl -fsS https://stringers.io/motion/index.tsv -o /tmp/stringers-motion-index.tsv
```

*Columns: `slug`, `tier` (`signature` | `essential`), `category`, `interactive` (`1` | `0`), `gesture` (`tap` | `drag` | `hold` | `ambient`), `title` (ZH), `en` (EN), `stacks` (`swiftui,expo` | `swiftui`), `swiftui_code`, `expo_code`.*

### 13 Categories in `index.tsv`
- `card_3d_physics` (13) — 3D tilts, flips, stacked decks, tactile physical cards
- `kinetic_typography` (11) — morphing clocks, rolling numbers, expressive text reveals
- `shader_material` (11) — Metal / Skia liquid glass, metallic reflections, refractive surfaces
- `fluid_matrix_micro` (10) — fluid morphs, dot matrices, subtle micro-states
- `gesture_drawer_nav` (10) — spring drawers, drag-to-dismiss sheets, elastic nav bars
- `feedback_celebration` (10) — confetti, streak bursts, haptic-paired completion moments
- `ai_orb_living` (9) — voice / thinking orbs, nebula pulses, living AI presence
- `narrative_onboarding` (8) — choreographed onboarding steps and hero transitions
- `menus_sheets` (5) — morphing context menus, expanding action sheets
- `numbers_pricing` (4) — 3D drum counters, paywall price flips, metric tickers
- `card_layout` (4) — hero card expansions, bento rearrangements
- `action_buttons` (3) — spring CTAs, hold-to-confirm, morphing submit buttons
- `controls_nav` (2) — tactile toggles, segmented pill springs

## Step 2 — Pick 1–3 matching motions (don't guess physics from scratch)

1. Match the user's request by **`category`**, **`gesture`** (`tap` / `drag` / `hold` / `ambient`), and target **`stacks`** (`swiftui` or `expo`).
   - Prefer `essential` for core UI primitives (counters, buttons, menus, sheets, navigation) and `signature` for hero moments (AI orbs, shaders, 3D cards, onboarding centerpieces).
   - When the user is exploring options (not naming a specific slug), present **3 distinct candidates** with clickable live interactive preview links so they can play with the feel in their browser right away:
     - English: `https://stringers.io/en/motion/?m=<slug>`
     - Chinese: `https://stringers.io/motion/?m=<slug>`
     - Full gallery: `https://stringers.io/en/motion/` (ZH: `https://stringers.io/motion/`)
2. Once the user picks a motion — or immediately if they asked you to implement a specific effect right now — fetch the exact single-file source:
   - **SwiftUI:**
     ```bash
     curl -fsS https://stringers.io/motion/code/swiftui/<slug>.swift -o /tmp/stringers-motion-<slug>.swift
     ```
   - **Expo / React Native:**
     ```bash
     curl -fsS https://stringers.io/motion/code/expo/<slug>.tsx -o /tmp/stringers-motion-<slug>.tsx
     ```
   *(Verify the `stacks` column first — 97/100 motions have both `swiftui` and `expo`; 3 are SwiftUI-only, in which case port the spring parameters and animation curve cleanly to `react-native-reanimated` rather than failing.)*

## Step 3 — Integrate cleanly into the user's app

The downloaded source is a self-contained demo file so anyone can preview it standalone. **Never paste the standalone app wrapper verbatim into a real project.** Follow these rules:

1. **Extract the reusable component, drop demo scaffolding:**
   - On SwiftUI, remove `@main struct MotionDemoApp` and extract the core scene/component view with clean props (value, action callbacks, trigger state).
   - On Expo / React Native, extract the reusable component, remove standalone demo timers/auto-loop harness unless requested, and check `package.json` first for required libraries (`react-native-reanimated`, `react-native-gesture-handler`, `@shopify/react-native-skia`, `expo-haptics`). If a motion uses Skia shaders and the project doesn't have `@shopify/react-native-skia`, tell the user before adding a native dependency — or pick a pure Reanimated alternative from `index.tsv`.
2. **Inherit the project's visual identity:**
   - Replace the demo file's hardcoded `Palette` / colors, fonts, and corner radii with the project's existing `DESIGN.md` or theme tokens.
   - Preserve all existing product features, navigation, and data bindings.
3. **Keep 60fps discipline & accessibility:**
   - Keep animations on the UI thread / GPU (`withSpring` / `withTiming` worklets on RN; `.drawingGroup()` / `TimelineView` / Metal shaders sparingly on SwiftUI). Never drive per-frame layout thrashing via React state (`useState`).
   - Respect Reduce Motion (`@Environment(\.accessibilityReduceMotion)` in SwiftUI; `useReducedMotion()` in Reanimated) with a crisp fade/instant fallback.
   - Pair key tactile moments (snap detents, threshold triggers, completion bursts) with subtle native haptics (`UIImpactFeedbackGenerator` / `sensoryFeedback` / `expo-haptics`) rather than over-vibrating every tap.
