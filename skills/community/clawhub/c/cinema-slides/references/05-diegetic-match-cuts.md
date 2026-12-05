# 05 — Continuous 3D Cinema Continuity (Zero 2D Curtain Wipes)

Real cinema cuts NEVER slice two unrelated 2D pictures apart with an arbitrary black bar, expanding circle, wave line, or card crease (`FAKE_2D_WIPE_RISK`), and NEVER blanket an unrelated world in generic brown/gray fog just to teleport to a completely different prop (`FOG_TELEPORT_OVERUSE_RISK`). Continuity lives in **element-anchored causality, shared 3D space, uninterrupted camera velocity, physical occlusion, and optical geometry alignment**.

---

## 0. Element-Anchored Causal Transitions ("元素切入转场铁律")

Every cross-world cut `(A -> B)` MUST originate from a **visible physical element, prop action, aperture, or geometric contour already inside Act A** that morphs into or opens directly onto Act B:

- **Motif-Triggered Morph / Aperture**: An ink drop hitting white paper expands across the lens to become the dark reflective water surface of the next act (and stays dried on that same sheet in the finale); a single brightly lit grid tile zooms until its glowing rim becomes the doorway/lantern window of the next act.
- **Foreground Motif Occluder (`occluder-pass`)**: An architectural rib, swinging clock hand, or sliding calendar leaf *physically mounted inside Act A* sweeps across `z_near` at matched screen speed to uncover Act B behind it.
- **No Unmotivated Fog Cuts**: If hiding transitions with generic fog cards/veils would leave the two scenes feeling randomly stitched together, redesign the world layout so Act A transforms into Act B via `one-take`, `occluder-pass`, `match-cut`, or an organic 4-corner `portal-*`.
- **Non-Collapsing Elevated Surface Handoffs & Same-Pedigree Morphing**: When Act A elevates a surface into 3D physical relief/architecture, do not flatten it back to `y = 0` just to enter Act B — lock Act B's entry camera directly onto the elevated top surface at 0-pixel diff. Likewise, when an in-place cut or sweep transforms a surface into a finer structure, preserve the existing material pedigree (dark base, optical reflections, micro-detail density) and carve/morph continuously rather than hard-swapping into coarse alien blocks.

---

## 1. Six Genuine Cinema Continuity Mechanisms (+ Strict Rules)

Choose each cut in your **Storyboard Seam Continuity Matrix** *before* modeling worlds:

1. **`one-take` (`0s`, Zero Cut) — Shared-World Continuous Shot**:
   Place 2+ consecutive acts inside the **same 3D world coordinates** while geometry, lighting, or architectural folding mutates live on camera (e.g., walking down a corridor whose varied memories flatten and accordion-fold behind you, or climbing vertically from one tabletop cell to reveal a 4,000-cell field). Best unbroken continuity and **zero alignment risk even in single-pass generation**.
2. **`occluder-pass` (`0.75s`) — Real 3D Foreground Occlusion Sweep**:
   Drive an actual 3D prop inside Act A (passing rail car, descending press head, swinging clock arm, sliding calendar divider, doorway jamb passing `z_near`) across the lens during `st.exit` so it fills/crosses the frame right at `t = 0.50`, uncovering Act B moving in the **same screen velocity** behind it.
3. **`atmosphere-pass` (`1.35s`, STRICTLY RARE: `<= 1` per deck, NEVER consecutive, `FOG_TELEPORT_OVERUSE_RISK`) — Volumetric Fog / Steam / Darkness Veil**:
   Reserve ONLY for genuine environmental mist, steam, cloud layer, or dark tunnel shared physically by both connected worlds tuned to `passColor: [r, g, b]`. **Hard cap: maximum ONE `atmosphere-pass` in the entire deck, NEVER back-to-back across adjacent cuts.** Using colored fog to erase World A and teleport into an unrelated World B triggers `FOG_TELEPORT_OVERUSE_RISK`.
4. **`whip-cut` (`0.72s`) — Velocity-Coupled Whip Pan / Crane Acceleration**:
   Act A MUST genuinely accelerate its camera rotation/translation (`Ease.in2` on `st.exit`) along `velDir`, while Act B enters **already moving** (`Ease.out3`) in the exact same vector and decelerates into beat 0 (connecting spatially, e.g., whipping upward off a desk surface into aerial elevation). `WHIP_CUT_FS` applies inward-safe 16-tap directional motion blur only across the peak `0.72s` whip.
5. **`match-cut` (`1.05s`) — Graphic & Vanishing-Point Alignment (`uFocalUv`)**:
   Lock Act A's exit camera and Act B's entry camera so dominant screen-space geometry (a watch rim -> circular stone pool, a lit stone cell -> warm lantern frame, a corridor vanishing point -> tabletop dial) sits at the **same projected screen coordinates & focal tangent**. *(Note: verify & tune with a 5-frame browser filmstrip so the seam locks sub-pixel across steps.)*
6. **`portal-push` / `portal-pull` (`2.2s`, target <= 40%, < 60% hard ceiling of cross-world cuts) — 4-Corner 3D Homography (`getPortalCorners`)**:
   Use ONLY when an actual screen, lens, doorway, window, or mirror organically exists in the world, enforcing the **3 Portal Homography Alignment Invariants**:
   - **Exact Rendered Camera Sync**: Project `getPortalCorners(st, aspect)` from `this._lastCam` recorded during `render()` (same `tSec`, `mouse`, `aspect`), targeting the **visible far cutout plane** of a thick 3D doorway.
   - **Full 4-Corner Containment & Aspect Parity**: At transition start (`exit = 0` / `enter = 1`), all 4 corners must sit strictly inside `[0.08..0.92]` on both desktop and mobile so Act B never squashes or inverts coordinates.
   - **Zero Double-Zoom + Crisp `fwidth` AA**: Never dolly the 3D camera with `st.exit` while homography expands the quad; use hyperbolic perspective dolly `k = (u * s0) / (1 - u * (1 - s0))`, `fwidth(box)` edges, and hairline `<= 0.16` chamfer catches.

---

## 2. Hard Bans: Lazy Fog-Teleportation, 2D Curtain Wipes & Outward UV Clamping

- **Banned Lazy Fog-Teleportation (`FOG_TELEPORT_OVERUSE_RISK`)**: Never repeat `atmosphere-pass` (`>= 2` total or any consecutive pair) to dodge modeling spatial or element-anchored continuity between unrelated scenes.
- **Banned Legacy 2D Wipes (`FAKE_2D_WIPE_RISK`)**: Never use `occlusion-wipe` (fake 2D black stripe), `iris-bloom` (2D blurry circle cutout), `fluid-wash` (2D sine/fbm curtain line), `plane-fold` (2D card crease), or bespoke `registerTransition()` shaders that wipe `uTexA -> uTexB` across a `smoothstep(edge - w, edge + w, axis/dist)` boundary without volumetric atmospheric fill or 4-corner 3D homography.
- **Strictly Inward UV Scaling (`TRANSITION_UV_OUTWARD_CLAMP_RISK` / `TRANSITION_EDGE_SMEAR_RISK`)**: Never expand sampling UVs outward past `[0, 1]` (`uv + (uv - center) * k` or `uv + parallax`) inside `clamp(..., 0.002, 0.998)`, which smears outer rows into barcode stripes along bottom/side borders. Always pull toward `0.5` or `uFocalUv` (`mix(vUv, focal, k)`).

---

## 3. Cut-on-Motion Pacing, Queueing & 5-Frame Filmstrip QA

- **Cut on Motion (`Ease.in2` -> `Ease.out3`)**: Keep final beats brisk before kinetic cuts (`hold <= 0.8s`), drive `st.exit` smoothly, and enter Act B with `Ease.out3` so momentum never dead-stops at chapter boundaries.
- **Caption Mutex (`capsOn <= 1`) & Reverse Symmetry**: Fade outgoing text out during `st.exit ∈ [0.0, 0.32]`, delay incoming text until `st.enter >= 0.68`, queue 1 rapid click (`queuedDir`, `1.55×`), and verify reverse symmetry + a **5-frame filmstrip (`0.10, 0.30, 0.50, 0.70, 0.90`)** before delivery.
