# 04 — Concrete 3D Worlds, Zero Recycled Generators & `2×2` GPU Parking

## 1. World-Building Mandate: Concrete Physical Staging

Every chapter must construct its own **recognizable physical environment or concrete mechanism** rather than swapping math equations inside one shared parametric strip factory (`RECYCLED_SCULPTURE_FACTORY_RISK`):

| Route | Best Suited For | Mandatory Quality Floor & Real-Time FPS Guidance |
|---|---|---|
| **A. Native WebGL2 `drawElementsInstanced` *(Primary 120 FPS Choice for Multi-Act Features)*** | Rich physical architecture, machinery, card walls, domino rows, power plants, cities, orbiting satellites | Solid beveled primitives + procedural atlases + front-face culled shadow pass + Fresnel PBR shading + sky dome. Effortlessly holds **100–120 FPS** even across live dual-scene transitions. |
| **B. Shader-First Three.js Scene Graphs** | Complex articulated assemblies & custom curved surfaces | Real inline Three.js (`THREE.InstancedMesh` / beveled geometries + custom PBR/surface shaders, directional shadows, sky domes). **Banned**: untextured toy `Box/Sphere/Cone` + raw `MeshStandardMaterial`, or floating abstract void sculptures. |
| **C. WebGL2 Raymarching / SDF *(Use Judiciously)* ** | Terrains, oceans, clouds, glass monoliths, refractive lensing | **Real-Time Cost Warning**: Heavy full-screen `>100`-step raymarching drops to **~30 FPS** during dual-scene transitions. Keep steps adaptive (`<= 80` steps, aggressive far-field stepping) and avoid back-to-back dual-SDF transitions. Enforce `map(ro) > 0.6`, `ign` jitter, `fwidth` AA. |

---

## 1.5. Spatial Topology Variety, Living World Motion & Anti-Bare-Box Detail

- **Ban Corridor Syndrome**: Never turn everyday interior spaces (a study, childhood room, tabletop, workshop, courtyard) into `40m–120m`-long straight rectangular tubes built solely for linear `-Z` camera tracking. Vary spatial footprints genuinely across acts (an enclosed `4m×5m` desk study with orbiting/tabletop arcs vs a focused fold-able paper volume vs a wide exterior horizon).
- **Ban Dead Museum Dioramas**: Moving the camera through a completely frozen world is not cinema. Every world needs ongoing physical motion tied to the thesis (rolling/colliding marbles, spreading ink, rippling water/light, swaying foliage shadows, folding leaves) rather than dead props standing still for 25 seconds.
- **Ban Bare-Primitive Labeling ("毛坯几何贴标签")**: Never compose four plain beams and a `7m` plank and label it a "desk", or scatter 14 bare bevelled cubes and label it "childhood", or stack sterile gray box racks and label them "calendars". Include recognizable lived-in secondary silhouettes (book stacks, pen/inkwell, framed windowsill casting window mullions, paper thickness/curl, brass joints, chair rim) so every frame convinces without captions.

---

## 2. Neighbor-Hot `2×2` GPU Parking (`syncParking`) & True Wall-Clock Resolution Governor

Never leave `park() {}` as an empty stub on multi-chapter decks (`STUB_PARK_RISK`), and never measure only CPU dispatch time in the FPS governor:
- **`gfx.target(owner, { scale, depth, w, h })`**: Track all scene-owned intermediate FBOs cleanly.
- **Neighbor-Hot Parking Window (`syncParking(cur)`)**: Keep `Math.abs(i - cur) <= 1` hot in VRAM (`park(false)`), while shrinking distant chapters (`|i - cur| > 1`) to **`2×2`** pixels (`gfx.park(this, true)`).
- **Idle Neighbor Pre-Warm (`scheduleIdlePrewarm`)**: Gently `init()` adjacent chapters (`cur + 1`, `cur - 1`, `cur + 2`) during idle frames.
- **`snapshots[sc.id]`**: Automatically capture `512×288` live textures on exit (under `silentPass = true`).
- **`warmAll(onProgress)` & Wall-Clock Two-Way DPR (`[1.0, 0.84, 0.70, 0.58]`)**: Cap `dpr <= 1.5` (and canvas width `<= 2048px`), and feed **`frameMs = Math.max(performance.now() - t0, dt * 1000)`** into `emaMs` so real GPU stalls actually trigger resolution scaling.
