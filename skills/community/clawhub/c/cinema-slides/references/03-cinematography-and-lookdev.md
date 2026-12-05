# 03 — Multi-Climate Cinematography, Dynamic Range & Anti-Moiré LookDev

Cinema achieves emotional breadth through **diverse lighting climates** — bright crisp daylight, warm architectural stone, cool overcast glass, twilight mist, and nocturnal contrast — rather than rendering every act in a single dark black room.

## 1. Multi-Climate Dynamic Range (`LOW_CONTRAST_WASH_RISK` & `MONOTONOUS_ENVIRONMENT_RISK`)

- **Contrast Both Bright and Dark Worlds**:
  - *Bright Daylight / Parchment Worlds*: Achieve strong contrast through crisp directional cast shadows, dark architectural ink/slate accents (`p05` grounded while `p95` reaches `0.85+`, keeping `p95 - p05 >= 0.25`) — never wash scenes in flat gray fog.
  - *Dramatic / Nocturnal Worlds*: Hold deep black anchors (`p05` in `0.02–0.14`) via cavity AO and `4:1–8:1` key-to-fill lighting.
- **Climate Alternation**: Ensure adjacent acts shift lighting temperature, sky key, and backdrop luminance organically across the talk rather than clustering every scene around the exact same black void (`MONOTONOUS_ENVIRONMENT_RISK`).
- **Sky-Safe Horizon Fog**: Apply exponential fog strictly on hit surfaces (`hitDist > 0.0`) with smooth far dissolve (`smoothstep(uMaxDist * 0.62, uMaxDist, hitDist)`).

---

## 2. Director Shot Scale, Lens Focal-Length Grammar & Framing

Avoid floating at the same eye-level medium distance across all beats and acts. Choreograph explicit camera-scale grammar:

- **Four-Tier Shot Scale Progression**:
  1. **Macro / Edge-Skimming Intimacy**: Skim within `0.8–1.5m` of terrain/surfaces with slight tilt to establish tactile grain, water ripples, or mechanical joints (`map(ro) > 0.6` still enforced).
  2. **Low-Angle Monumental**: Place `ro.y` below eye height looking slightly upward toward towering pillars, hulls, gates, or racks to give ideas physical weight.
  3. **Eye-Level Lateral Tracking**: Parallel dolly moves across repeating columns, domino cascades, or workbenches for rhythmic parallax.
  4. **Wide Aerial / Orbital Reveal**: Climb smoothly (`ro.y` rising cleanly while opening lens wide) to expose the entire spatial topology or horizon after an intimate setup.
- **Focal-Length & True Hitchcock Dolly-Zoom (`uFov / D ≈ const`)**: Drive focal length intentionally per beat rather than freezing one constant FOV:
  - *Raymarching SDF (`uFov` acts directly as focal length `f` in `normalize(vec3(uv, uFov))`)*: Lower `uFov` (`0.90–1.30`) gives a **wide-angle spatial vista**; `1.45–1.70` gives natural cinema; higher `uFov` (`1.90–2.80`) creates **telephoto compression**.
  - *True Hitchcock Dolly-Zoom (Vertigo Effect)*: Pull distance `D` along a fixed sightline logarithmically (`d = exp(mix(log(d0), log(d1), k))`) while scaling `uFov` proportionally (`uFov / d ≈ const`, holding the hero subject's projected screen height within `< 2%` drift) so the hero stays locked in center frame while the entire background violently compresses and surges forward. When surrounding structures grow during a Dolly-Zoom, order their emergence so new foreground objects do not occlude the hero silhouette.
  - *Three.js `PerspectiveCamera.fov` (vertical degrees)*: Higher angles (`60°–75°`) give wide expansive vistas; `40°–50°` gives natural cinema; narrower angles (`22°–32°`) give telephoto compression.
- **Breaking the Scale-Invariant Wallpaper Trap ("破尺度不变壁纸三法则")**: When zooming continuously into nested/recursive subdivisions, scaling camera height by the exact same `1 / 2^L` factor cancels out visual progress and leaves the screen looking like an unchanging tiled wallpaper. Break the trap with three rules: (1) preserve **parent-generation outer boundaries as physical scale references** (e.g., towering outer walls framing finer nested interiors); (2) trigger **real morphological mutation** in deeper stages so late generations look genuinely transformed rather than re-colored squares; (3) choreograph a **multi-act camera reversal** (e.g., spiral dive → low high-speed skim → dramatic `Pull-Back Reveal`) to expose the true nested abyss in one unforgettable beat.
- **Sightline & Multi-Order-of-Magnitude Camera Discipline**: Never trap a chapter meant to show wide expansion or accelerating propagation inside a narrow blind alley between foreground walls — open to an unobstructed vantage first, then dive into intimacy only after the macro wave has landed. Across multi-order-of-magnitude plunges (e.g., orbital to planetary/stellar close-up), interpolate distance logarithmically and reconstruct `ta` from `ro + norm(dir) * dist` so mixing log positions with linear targets never flips the sightline behind the camera.
- **Foreground Parallax, Off-Center Weight & `camBreath`**: Frame key subjects off-center (`left` or `right` third opposite lower captions), tuck subtle foreground silhouettes near the lens edge for depth parallax, and apply dual-frequency **`camBreath(tSec, amp, seed)`** damped cleanly before crisp doorway alignments.

---

## 2.5. Real-World Scale & Proportion Grounding (`1 unit = 1m` 比例尺自洽铁律)

Nothing breaks believability faster than distorted physical scale inside a recognizable human room — a child's glass marble blown up to the height of a person (`1.3m` bowling boulder), a sheet of notebook paper stretched `5.7m` wide like a bed sheet, or human-sized blocks drifting beside a standard doorway.

- **Commit to One Calibrated World Metric (`1 unit = 1 meter`)**:
  - Architectural anchors: doorway `~2.1m H × 0.9m W`, ceiling `~2.8–3.2m`, desk height `~0.75m`, desk width `~1.4–1.8m`.
  - Handheld/everyday anchors: notebook paper `~0.25–0.40m`, mug `~0.09m`, mechanical watch/dial `~0.04–0.12m`, glass marble `~0.016–0.028m` (never `0.5–1.3m` inside a room!), ink drop splatter `~0.008–0.025m`.
  - **Camera Interior Clearance Guard**: Always verify every knot `[x, y, z]` and spline overshoot along interior tracks stays strictly inside walls, floors, and ceilings (`y_ceil - margin`, `x_wall - margin`) so opening or closing frames never clip behind a ceiling slab.
- **Macro via Camera Proximity, NEVER Monster Scaling**:
  - Do NOT enlarge small objects 20–50× so a lazy `y = 4.6m` distant camera can see them!
  - Instead, keep objects at their honest `1u = 1m` scale and fly the camera genuinely close (`0.05–0.35m` from tabletop surface with `near = 0.004–0.012`), tightening lens focal length so depth perspective and shadow grain read unmistakably as tactile macro photography.
- **Archetype Silhouette, Physical Materiality & Anti-Cheap-FX Law**: Every prop must read as its real physical counterpart *muted without captions*. **Hard ban on cheap abstract sci-fi FX**: never substitute flying light spindles/data needles, glowing game-spell shockwave rings, random fluorescent dots scattered across dark floors, or plain boxes wrapped in painted neon stripes for real industrial/architectural/celestial materiality. Never pop props into existence mid-shot without physical entry cause (prefer clean minimalist staging over an inexplicable floating part). For macro instruments, ensure complete recognizable silhouettes, exact optical focus alignment, and box-filtered/analytic anti-aliasing to eliminate push-in shimmer.
- **Large-Scale & Celestial Realism Baseline**: For planets, stars, and cosmic vistas, use structured geographic/architectural contours or real observational textures instead of smeared noise blobs; layer starfields and particles across multiple size/luminance tiers with smooth distance attenuation; respect honest angular-diameter framing so giant bodies feel genuinely monumental rather than like glowing marbles.

---

## 3. Real-World 3D Rendering Pitfall Guards (`SPHERE_ATAN_MIP_SEAM_RISK` & Zero-Acne Shadows)

- **Spherical `atan(z, x)` UV Seam Defense**: Never sample a mipmapped planet/skydome texture using raw `atan(z, x)` UV without handling the `±π` wrap discontinuity — adjacent pixels jump from `u ≈ 1.0` to `u ≈ 0.0`, forcing the GPU to sample the coarsest dark mipmap level along a razor-sharp seam across poles/continents. Fix cleanly by setting **`mips = false`** (`gl.LINEAR` without `generateMipmap`) on equirectangular textures OR computing wrap-free derivatives via **`textureGrad(..., dFdx(vec2(atanPos, v)), dFdy(...))`**.
- **Zero-Acne & Crisp Macro Shadow Mapping**:
  - Enable front-face culling during shadow pass (`gl.enable(gl.CULL_FACE); gl.cullFace(gl.FRONT);` then restore `BACK` / disable for single-sided props) paired with slope-scaled + subtle normal offset bias so floors and walls never show zebra striping.
  - **Tight Dynamic Shadow Frustum for Macro Close-Ups**: Never light a tabletop or paper close-up using a wide `20–36m` room-scale `NEAREST` shadow map — texels blow up into giant stair-stepped Minecraft blocks across white paper! Fit orthographic `focus` and `span` tightly to the active camera region per act/distance (e.g., `span ≈ 2–6m` on close-up paper beats vs `20–30m` down long corridors) and use multi-tap rotated/Poisson PCF (at least `8–16` taps or bilinear hardware comparison) so close-up cast shadows stay soft and stair-free.
  - Skip writing ultra-thin sheets/papers (`thickness < 0.05`) into the shadow pass so dynamic flyers never self-shadow into broken triangles.
- **Legible Text / Number UV Parity Guard**: Never apply alternating horizontal UV flips (`u = 1.0 - u` on odd leaves/backfaces) to instanced geometry displaying numerals, calendar grids, signage, or dials — otherwise half the faces render mirror-backwards text (`08` / Chinese glyphs flipped). Keep text UVs strictly forward-reading on whichever side faces the camera.
- **Physical Grounding & Natural Materials Check**: Inspect keyframes visually — confirm cables actually plug into probes/sockets and overhead gantries attach to visible pillars rather than terminating in mid-air. Never apply strong 1D periodic `sin()/cos()` normal bands to asphalt roads or standing pools (which look like zebra washboards — use rotated multi-octave `fbm` ripples with subtle amplitude), and never scatter isolated smooth `sphere()` ellipsoids as hills under high aerial cameras (build terraced ridges/SDF strata).
- **GLSL `pow()` / `asin()` & HDR Bloom `NaN` Black-Square Firewall**: Always write `pow(clamp(1.0 - dot(n, v), 0.0, 1.0), p)` and `asin(clamp(n.y, -1.0, 1.0))` — unclamped `1.0 - max(dot(n, v), 0.0)` can drop slightly below `0.0` due to float precision, returning a `NaN` pixel that multi-pass Bloom dilates into a solid `~30×30px` black square. Preserve `isnan`/`isinf` sanitization in `BLOOM_EXTRACT_FS` and `PRESENT_FS`.
- **Aerial Ground-Slab Horizon Dissolve**: Never let finite city or terrain ground slabs terminate as a razor-sharp rectangular tablecloth edge against the sky under aerial cameras — dissolve outer boundaries smoothly into sky-matched horizon fog (`smoothstep(far0, far1, dist)`).

---

## 4. Anti-Moiré Solid Geometry & Four SDF Precision Laws

- **Ban Un-Antialiased High-Density Ribbon Slices**: Rendering 50–100 thin metallic slivers or concentric disc grooves into a non-MSAA offscreen HDR FBO causes severe stair-stepping and concentric moiré shimmer. Build solid beveled volumes or SDF forms paired with `fwidth()` analytical surface lines (`lineAA`).
- **Four SDF Laws**:
  1. Camera clearance: `map(ro) > 0.6` along all beat trajectories.
  2. Conservative Lipschitz steps: `t += h.x * 0.45` on warps/CSG booleans.
  3. Blue-noise ray jitter (`ign(gl_FragCoord.xy)`) to abolish concentric step-banding.
  4. Analytical `fwidth()` AA on all grids, architectural seams, and contours.

---

## 5. 35mm Optical Cinema Post-Processing Pipeline

Composite linear HDR FBO renders (carrying WebGL typography) through `presentPass` with **optical exposure adaptation** (`liveExp = mix(liveExp, postGrade.exp, 0.08)` so dark↔daylight cuts breathe smoothly like a camera iris instead of flashing starkly):
1. **Subtle Radial Chromatic Dispersion (`uCA`: `0.0008–0.0020`)**
2. **HDR Bloom + Warm Emulsion Halation (`uHal`: `0.10–0.38`, dialed gentler on daylight scenes)**
3. **AgX Filmic Tonemapping + Dynamic Contrast (`uContrast`)**
4. **Time-Animated Monochrome Film Grain (`uGrain`: `0.014–0.024`)**
5. **Triangular Dither + `0.9985` Pure-White Guard + Blackout `(1.0 - uBlack)`**
