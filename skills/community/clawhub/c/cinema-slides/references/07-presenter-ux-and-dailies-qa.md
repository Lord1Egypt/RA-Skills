# 07 — Zero-Chrome Cinema Stage & Real-Time Dynamic Dailies QA (v16)

Verify **every chapter** statically AND via **real-time dynamic headless Chromium probing** before delivery. In v16, automated + visual QA explicitly rejects **lazy fog-teleportation (`FOG_TELEPORT_OVERUSE_RISK`)**, **2D curtain-wipe翻页 cuts (`FAKE_2D_WIPE_RISK`)**, **outward UV edge-smear (`TRANSITION_UV_OUTWARD_CLAMP_RISK` / `TRANSITION_EDGE_SMEAR_RISK`)**, **cheap abstract sci-fi FX & unmotivated prop pop-ins**, **scale-invariant wallpaper loops & blind-alley framing**, broken `1u = 1m` real-world scale or abandoned one-shot hero props, blocky macro shadows or mirrored text UVs, broken Tap-vs-Drag interactions, CJK orphan punctuation, live rAF stalls, and silent-by-default audio.

## 1. Pure Full-Window Stage & `window.__deck` Contract

- *"One full-window picture. The only chrome is what the presenter asks for."*
- At rest, `#ui` is a full-viewport (`inset: 0`) transparent overlay containing **only** `<div id="cap"></div>` and `<div id="in3d"></div>` — zero `<header>`, `<footer>`, bottom progress lines, timelines, persistent chapter counters, or play buttons. `#in3d` anchors `.pin3d` callouts via viewport `%` (`xPct%, yPct%`).
- **Tactile Controls (Tap-vs-Drag Split)**: `Space`/`→`/`Enter`/short tap (`<8px`, excluding opening-title audio unlock `suppressTap`) advances cleanly even on interactive beats (`queuedDir` at `1.55×` mid-cut); `←`/`Backspace` rewinds with `0.55×` reverse symmetry and neighbor-hot (`|i - cur| <= 1`) VRAM readiness; pointer drags (`>8px`) modulate `scene.pointer` and extend `pointerHoldUntil`; `N` Notes; `O` Overview (`jump()` switches score with `delayMs: 0`); `B` Blackout; `C` Captions; `F` Fullscreen; `A` Autoplay; `M` Mute; `Escape` Close drawer; `?`/`H` Help.
- **Test Harness (`window.__deck`)**: Expose `cur, sub, trans, auto, muted, scenes, snapshots, TRANSITIONS, ctx` (including `registerTransition`, `registerTransitionSound`, `view.wrapLines`), `advance, back, go, jump, setAuto, toggleBlack, mute, info, warmAll, start` and `test: { seek(i, b, frac), trans(from, to, t, reverse), perf(frames), resize(w, h), draw(t) }`.

---

## 2. Deal-Breakers (v16 一票否决红线)

Reject and fix immediately if any fail static check, live dynamic Chromium QA, or multi-frame visual inspection:

1. **Lazy Fog-Teleportation, Fake 2D Curtain Wipes & Outward UV Edge Smear (`FOG_TELEPORT_OVERUSE_RISK` / `FAKE_2D_WIPE_RISK` / `TRANSITION_UV_OUTWARD_CLAMP_RISK` / `TRANSITION_EDGE_SMEAR_RISK`)**: Repeating `atmosphere-pass` (`>= 2` or consecutive) to bridge unrelated worlds, any 2D screen-space edge/circle/wave/fold curtain between `uTexA` and `uTexB` (`occlusion-wipe`, `iris-bloom`, `fluid-wash`, `plane-fold`, or custom line/circle `smoothstep` wipes), or outward UV sampling creating clamped bottom/side barcode streaks. Use `one-take`, `occluder-pass`, aligned `match-cut`, `whip-cut`, earned 4-corner `portal-*` (target `<= 40%`, `< 60%` hard ceiling of cross-world cuts), or rare non-consecutive `atmosphere-pass` (`<= 1`).
2. **Persistent Player Chrome (`PLAYER_CHROME_VIOLATION` / `VISIBLE_CHROME_VIOLATION`)**: Any visible `<header>`, `<footer>`, bottom progress/timeline bar, `<button>`, persistent counter, or copy like `"开始放映"` / `"交互电影"`.
3. **Default-Muted, Hard-Cut Audio or Drones (`DEFAULT_MUTED_AUDIO_RISK` / `SILENT_AFTER_GESTURE_RISK` / `AUDIO_CLIPPING_RISK` / `CONSTANT_DRONE_AUDIO_RISK`)**: Initializing `muted = true`, silent after click, `peak > 0.98`, endless oscillators/looping sine buffers, or skipping J/L-Cut sound bridges (`delayMs`) and apex-locked transition foley.
4. **Abstract Sculpture Void (`RECYCLED_SCULPTURE_FACTORY_RISK` / `MONOTONOUS_ENVIRONMENT_RISK`)**: Floating Mobius strips, concentric spinning metal hoops, isolated smooth spheres pretending to be aerial terrain, or 1D periodic sine zebra stripes on wet roads/water.
5. **Tap-Swallowing Interactive Beats, Drawer & Focus Bugs (`DRAWER_ESCAPE_BROKEN`)**: Unconditional `dragCaptured` swallowing short `<8px` taps on interactive beats, `Escape` failing to close `.over`/`.notes`/`.help`, or `jump()` forgetting `scenes[cur].enter()`.
6. **Stalled Cuts, Double Captions & CJK Orphan Punctuation (`FROZEN_TRANSITION_RISK` / `TRANSITION_DOUBLE_CAPTION_RISK` / `UNIFORM_TRANSITION_RISK` / `CONSECUTIVE_TRANSITION_STREAK`)**: `capsOn > 1` mid-handoff, un-synced `getPortalCorners`, or punctuation (`。，、；：！？`) orphaned alone on a portrait subtitle line.
7. **Live Cadence Stalls & Portrait Squash (`SEVERE_LIVE_STALL_RISK`)**: Live `rAF` stalling (`maxMs > 400`), inactive wall-clock `frameMs` governor, or squashed `390×844` mobile typography.
8. **Spherical `atan` Mipmap Seams (`SPHERE_ATAN_MIP_SEAM_RISK`) & Shadow Acne**: Polar `±π` seams (`mips = false` / `textureGrad` missing) or shadow striping on thin geometry.
9. **Bright-Scene Heavy Dark Scrim & Exposure Pop**: Smothering daylight/white-room frames under heavy dark bottom gradients instead of crisp `darkInk: true`, or un-smoothed bright↔dark exposure jumps (`liveExp`).
10. **Pacing Bloat, Stub Park & Contrast (`PACING_BLOAT_RISK` / `EXPONENTIAL_SNAP_RISK` / `FROZEN_INTRA_BEAT_RISK` / `STATIC_SEQUENCE_RISK` / `STUB_PARK_RISK` / `LOW_CONTRAST_WASH_RISK`)**: `>8s` beats lingered over static scenes, missing Cut-on-Motion flow, `>50%` single-beat acts, empty `park() {}`, or WebGL/console errors.
11. **Disconnected Metaphor Collage, Corridor Syndrome, Dead Dioramas, Broken Scale & Audio Desync (`FOG_TELEPORT_OVERUSE_RISK`)**: Visually inspect ALL dailies frames, 5-frame filmstrips, and audio cue mapping to reject:
    - Unrelated metaphor boxes held together by fog (`atmosphere-pass` > 1 or back-to-back); every cut must stem visibly from an element/motion inside Act A, and every hero prop/event (ink drop, dial, artifact) must either drive a cut or return in the finale.
    - Giant monster-scaled everyday props (`1m` marbles, `5m` paper next to doors) or **Corridor Syndrome** (`45m`-long straight tunnel "studies") — macro framing must come from real camera proximity (`0.05–0.35m`).
    - **Dead Dioramas & Ghost Foley**: frozen motionless props accompanied by phantom `creak`/`chime`/`thud` cues, or climatic audio silence wired to the wrong chapter/beat.
    - **Bare-Primitive Props & Tone-Breaking HUD Decimals**: 4-pillar bare-plank "desks", server-rack "calendars", or clinical `×6.2` decimal pins inside poetic/philosophical films.
    - Interior camera poses clipping above ceilings (`eye.y >= ceiling.y`), blocky Minecraft stair-stepped shadows on macro close-ups (`span` too wide / `NEAREST` texels), and horizontally mirrored backwards text/date/calendar UVs (`u = 1 - u`).
12. **Cheap Abstract FX, Unmotivated Pop-Ins, Wallpaper Scaling & Blind-Alley Framing**: Visually inspect continuous sequences to reject:
    - Flying light spindles/needles, glowing game-spell shockwave rings, random fluorescent dots on dark floors, plain boxes wrapped in painted neon stripes, or props popping in without physical entry cause.
    - Scale-invariant recursive zooming that looks like a static repeating tile wallpaper, narrow blind alleys blocking macro expansion/acceleration beats, or decelerating `Ease.out*` curves paired with "faster every round" narration.

---

## 3. Portable Full-Deck Verification Workflow (Anti-Static-Frame-Delusion)

```bash
node ./scripts/verify-deck.mjs /abs/path/to/deck.html
node ./scripts/verify-deck.mjs /abs/path/to/deck.html --browser
```
(Or `--emit-playwright > /tmp/dailies.mjs && node /tmp/dailies.mjs` in Playwright environments.) **Never judge motion quality from isolated single stills**: inspect **continuous multi-frame evolution sequences** across every transition (`0.08, 0.30, 0.55, 0.80` + reverse), every multi-stage transformation (early/mid/late frames confirming real morphological change and smooth material continuity), any Hitchcock Dolly-Zoom (verifying hero projected pixel height stays within `< 2%` drift while background compresses), and any accelerating wave (early/mid/late frames confirming open sightlines and visible acceleration). Clearly separate **offscreen software pixel-diff seam audits** (desktop + `390×844` portrait) from **real hardware GPU `scale: 1` performance verification** (`avgMs`/`maxMs`).
