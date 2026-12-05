---
name: cinema-slides
description: Create and verify topic-native, continuous WebGL interactive cinema talks (v16) — Design-First Storyboard Alignment, Seam Continuity Matrix with Causal Hero Motif & Chekhov's Gun Callback, Real-World 1u=1m Physical Scale & Physical Materiality (zero cheap abstract FX or unmotivated prop pop-ins), Irreversible Dimensional Escalation & Non-Colliding Act Silhouettes, Advanced Camera Grammar (anti-wallpaper scale anchors, true Hitchcock Dolly-Zoom, semantic easing), Element-Anchored 3D continuity cuts (shared-world one-take, occluder-pass, match-cut, whip-cut, earned 4-corner homography portals, rare atmosphere-pass <=1/deck never consecutive; zero fog-teleportation or 2D curtain wipes), Cut-on-Motion momentum, J-Cut/L-Cut 3-act procedural orchestra + apex-locked foley without sine drones, Tap-vs-Drag pointer hygiene, CJK kinsoku typography, neighbor-hot 2x2 GPU parking, and continuous-sequence visual + real-hardware GPU Dailies QA.
---

# Cinema Slides (v16 — One-Take Interactive 3D WebGL Presentations)

Build a **continuous, unbroken 3D interactive cinema film** inside a single self-contained HTML file — concrete physical worlds anchored to a single evolving hero motif, `1u = 1m` real-world proportions, element-anchored 3D continuity cuts, Cut-on-Motion camera momentum, J/L-Cut sound bridges, optical exposure breathing, and a pure zero-chrome full-window frame.

> **CRITICAL**: [templates/deck-starter.html](./templates/deck-starter.html) is **engine plumbing only** (Beat Clock + `Ease.in2`/`Ease.out3` Cut-on-Motion + `st.cue` keyframe foley, 6 genuine continuity transitions `one-take` / `occluder-pass` / `match-cut` / `whip-cut` / pixel-locked `portal-push`/`pull` / rare `atmosphere-pass`, optical exposure adaptation, CJK kinsoku aspect-independent WebGL typography + `#in3d` pins, neighbor-hot `|i - cur| <= 1` `2×2` FBO parking + wall-clock DPR governor, J/L-Cut Cinema Orchestra `audio.setScene({ bpm, phrases }, { delayMs })`, Tap-vs-Drag `scene.pointer`, and `window.__deck.test`). **Never** copy its coastal stone doorway or cove world into your topic deck!

## Storyboard First: The Seam Continuity Matrix (Before Writing Code)

Do NOT build 5–12 unrelated metaphor boxes and glue fog clouds or arbitrary 2D curtain wipes between them afterward. **Never cap narrative chapter count arbitrarily** — let the subject dictate as many acts as it needs (typically 4–5 for focused stories, 6–12+ for full features). Instead, budget **1–4 causally connected physical worlds (recommended 2–4, or up to 5 only when every space shares an unbroken physical/motif thread)**: carry multiple consecutive acts inside a shared world via `one-take` real-time geometry/lighting evolution, and reserve cross-world 3D cuts for genuine spatial transformations, locking every seam `(i -> i+1)` explicitly:

| Scope Tier | Narrative Acts (Unbounded) | Physical 3D Worlds & Continuity Budget |
|---|---|---|
| **Focused Piece** | **4–5+ acts × 3–4 beats** (~1.5–2.8 min, `dur: 3.5–6.5s`) | **1–3 causally linked 3D worlds**, carrying consecutive acts via `one-take` transformations + element-anchored transitions |
| **Deep Feature** | **6–12+ acts × 3–4 beats** (~2.5–4.5 min, `dur: 3.5–7.5s`) | **2–4 causally linked 3D worlds (max 5 if motif-bound)** — bridge same-world acts via `one-take` (2+ continuous seams), and cross-world seams via element-anchored `occluder-pass` / `match-cut` / `whip-cut` / earned `portal-*` (target `<= 40%`, `< 60%` hard ceiling) / rare `atmosphere-pass` (`<= 1` total, NEVER consecutive) |

For **every** adjacent seam `(A -> B)`, define in your plan:
1. **Hero Motif & Chekhov's Gun Thread**: Name the single recurring physical spine/object carried across acts. **Ban one-shot disposable props/events** — any hero prop or dramatic event (e.g., an ink drop, clock hand, tear, fracture, beam) MUST either physically trigger/open the next transition OR return transformed in an earned finale callback.
2. **Element-Anchored Entry Point**: For every cross-world seam `(A -> B)`, name the concrete object, aperture, reflection, or motion *already inside Act A* that drives or morphs into Act B (`one-take` world transform, real 3D foreground occluder sweep `occluder-pass`, directional velocity `whip-cut`, pixel-aligned `match-cut`, organic 4-corner frame `portal-push/pull`, or rare volumetric `atmosphere-pass` `<= 1`).
3. **Exit Pose ↔ Entry Pose (`Ease.in2` -> `Ease.out3`)**: Keep final beats brisk (`hold <= 0.7s` before kinetic cuts) and tight (`dur: 3.5–7.5s`, avoiding `PACING_BLOAT_RISK`) so the camera cuts *on motion*, entering Act B already moving (`Ease.out3`) rather than braking to zero or lingering over dead static scenes.
4. **J/L-Cut Sound Bridge**: Let Act A's final chord/reverb tail carry across the cut while Act B's ambience pre-laps smoothly (`delayMs`), locking foley impact (`whoosh`/`slam`/`chime`) to `t = 0.45–0.50`.

## Honest Engineering Rule: One-Shot Safe Cuts vs Visually-Iterated Match-Cuts

- **High-reliability one-shot continuity** (even without visual screenshot iteration): prefer **`one-take` shared-world continuations & transformations**, **foreground-motif `occluder-pass`** (a motif prop in Act A crossing `z_near` to reveal Act B), and **engine-coupled `whip-cut`** (when camera direction connects spatially).
- **Rare volumetric `atmosphere-pass` (`<= 1` per deck, NEVER consecutive, `FOG_TELEPORT_OVERUSE_RISK`)**: strictly demoted to **at most once** in an entire talk, ONLY where organic fog/steam/night physically unites two causally related spaces — **never** use uniform colored fog/mist to erase World A and teleport into an unrelated World B.
- **High-precision `match-cut` (vanishing-point/contour alignment) & `portal-push/pull`**: only claim precision alignment after capturing and inspecting a **5-frame multi-timestep filmstrip (`0.10, 0.30, 0.50, 0.70, 0.90` + reverse)** in real Chromium to tune coordinates until the seam locks sub-pixel across every step.

## Four Unbreakable Cinema Laws (v16)

1. **Physical Materiality, Causal Hero Motif, Irreversible Escalation & Real-World Scale (`1u = 1m`)**
   - Pass the **Mute + No-Subtitles Test** AND visual causality check in every act: ban disconnected metaphor collages, one-shot disposable props, dead museum dioramas, **Corridor Syndrome**, bare-primitive labeled props, abstract studio void sculptures (`RECYCLED_SCULPTURE_FACTORY_RISK` / `MONOTONOUS_ENVIRONMENT_RISK`), **cheap abstract sci-fi FX** (flying light spindles/needles, glowing game-spell rings, random fluorescent dots on dark floors, boxes wrapped in painted neon stripes), and **unmotivated prop pop-ins** (every prop must enter with physical cause or be omitted cleanly).
   - Enforce **Irreversible Dimensional Escalation & Scale Beyond Countability**: once an act elevates a flat motif into 3D physical volume, never collapse it back to flat 2D in the next act; stagger geometric languages and vantage points across consecutive acts so chapters escalate instead of colliding; when depicting exponential scale, expand progressively and fill space toward the horizon past human countability rather than scattering a few countable blocks on an empty slab.
   - Enforce **`1 unit = 1 meter` Real-World Scale**: never blow up miniature everyday props (`marbles`, `coins`, `ink drops`, `cards`) to monster sizes (`0.5m–1.3m` giant marbles) next to human-scale doorways or desks; achieve macro intimacy by bringing the camera close (`0.05–0.30m`, tight `near`) with a **tight macro shadow frustum**, **sub-pixel anti-shimmer**, and **forward-reading non-mirrored text/calendar UVs**.
   - Alternate daylight, architectural white/parchment, rain/twilight, and nocturnal/space climates using **optical exposure adaptation (`liveExp`)**; guard spherical `atan` seams (`SPHERE_ATAN_MIP_SEAM_RISK`), front-face shadow culling, HDR Bloom `NaN` black squares (`pow(clamp(1.0 - dot(n, v), 0.0, 1.0), p)` + `isnan`/`isinf` firewall), aerial ground-slab horizon dissolve, and water/asphalt noise (ban periodic 1D sine zebra stripes and smooth isolated ellipsoid spheres as aerial hills).
   - See [01-topic-native-dramaturgy.md](./references/01-topic-native-dramaturgy.md), [03-cinematography-and-lookdev.md](./references/03-cinematography-and-lookdev.md) & [04-3d-stage-architecture.md](./references/04-3d-stage-architecture.md).

2. **Element-Anchored Continuous 3D Cuts Only — ZERO Fog-Teleportation or Fake 2D Wipes**
   - **Element-Anchored & Zero Lazy Fog-Teleportation (`FOG_TELEPORT_OVERUSE_RISK`)**: Every transition must be visibly triggered by an element or continuous motion inside Act A; cap `atmosphere-pass` at **`<= 1` per deck** and **never consecutive**.
   - **Hard Ban on 2D Curtain Wipes (`FAKE_2D_WIPE_RISK`)**: Never slice between two unrelated 2D FBO textures using a screen-space gradient bar, circle cutout, sine wave boundary, or card fold (`occlusion-wipe`, `iris-bloom`, `fluid-wash`, `plane-fold`).
   - **Strictly Inward UV Safety (`TRANSITION_UV_OUTWARD_CLAMP_RISK` / `TRANSITION_EDGE_SMEAR_RISK`)**: Never sample transition UVs outward past `[0, 1]` into `clamp(0.002, 0.998)` (which stretches edge pixels into barcode stripes). Only scale inward toward `0.5` or `uFocalUv`.
   - See [05-diegetic-match-cuts.md](./references/05-diegetic-match-cuts.md).

3. **Zero Persistent Chrome, Topic-Driven Interactive Agency & CJK Kinsoku Typography**
   - `#ui` holds only `#cap` and `#in3d` — zero headers, footers, timelines, or buttons (`PLAYER_CHROME_VIOLATION`). Treat `#in3d` telemetry pins as strictly **topic-native and optional** — omit clinical HUD decimal counters (e.g., `×6.2`) inside poetic or philosophical films.
   - **Break Passive-Video Expectations Without Template Lock-In**: Give the presenter/viewer real, consequential interactive control (`scene.pointer`) where the subject invites it — let the topic dictate the interaction form (drag, orbit, trigger, scrub, or branching modulation) rather than cloning one fixed interaction pattern. Keep **Tap-vs-Drag separated** (`>8px` drag modulates `scene.pointer`; `<8px` short taps STILL advance cleanly; always handle `pointercancel` and clean rewind reset). Wrap CJK titles/subtitles with kinsoku line-start punctuation protection ([02-continuous-film-flow.md](./references/02-continuous-film-flow.md)).

4. **Default-Unmuted 3-Act Musical Arc, Zero Ghost Foley & Synced Silence**
   - Always boot `muted = false`; pre-arm Act 0 `pendingScore`; evolve Key/Mode/Leitmotif/BPM across acts with J/L-Cut overlap (`audio.setScene(..., { delayMs })`), frame-lock every `foley()` cue to visible physical motion (zero phantom creaks/thuds over frozen objects), lock dramatic silence precisely to the visual climax chapter/beat, and register transition sounds via `registerTransitionSound()` ([06-procedural-audio-design.md](./references/06-procedural-audio-design.md)).

## Design-First Alignment & Verification Before Delivery

- **Align Scene & Camera Direction Before Major Rewrites**: When redesigning a scene's visual metaphor or camera language with a user, align on a concise storyboard description (what physically happens, camera movement, and contrast) *before* rewriting shaders.
- **Anti-Static-Frame-Delusion Continuous Dailies QA**: Run [verify-deck.mjs](./scripts/verify-deck.mjs) (`--browser` + static) AND visually inspect **continuous multi-frame evolution sequences** (not isolated single stills!) across every chapter, portrait mobile frame, transition 5-frame filmstrip, and real hardware GPU `scale: 1` performance (clearly distinguishing offscreen software pixel audits from hardware GPU frame rates; see [07-presenter-ux-and-dailies-qa.md](./references/07-presenter-ux-and-dailies-qa.md)):
```bash
node ./scripts/verify-deck.mjs /path/to/your-deck.html
node ./scripts/verify-deck.mjs /path/to/your-deck.html --browser
```
