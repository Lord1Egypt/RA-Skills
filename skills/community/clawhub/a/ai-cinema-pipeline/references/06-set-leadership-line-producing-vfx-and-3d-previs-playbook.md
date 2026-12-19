# 06 · Set Leadership, Line Producing, VFX Supervision & 3D Previs Playbook
> **Director Skill Knowledge Base · Vol. 06 (DGA Set Management × Breakdown Scheduling & Crisis Triage × VES VFX Control × Blender Lit Color-Coded EEVEE Previs)**
>
> **Integration Note**: This volume supplies the complete Hollywood industrial manual for on-set command, breakdown scheduling, real-time crisis damage control, and VFX / virtual production supervision, while preserving 100% losslessly Chapter 6 of Knowledge Base `01` covering **Blender 3D Previs production specs and Mode 2 (On-Demand Highlight V2V) 4-piece deliverable standards**, aligned with the v3.1 `BLENDER_EEVEE` lit color-coded previs workflow.

---

## Part I · DGA Set Leadership, Chain of Command & Scheduling Formulas

### 1.1 Core On-Set Chain of Command
The reason a Hollywood set burns hundreds of thousands of dollars a day yet ticks like a Swiss watch is the **strict separation of authority and accountability** between the director and three core command hubs:
1. **Director**: The sole person holding final creative sign-off and authority to call "Action" and "Cut" to the cast; **strictly forbidden from hauling light stands or calculating catering budgets on set**—stay laser-focused on performance, framing, emotion, and rhythm.
2. **1st Assistant Director (1st AD)**: The director's **Chief of Staff & Time General**—runs Script Breakdown and Stripboard scheduling, enforces on-set safety, calls departments to order ("Quiet on set! Roll sound!"), and guards **"Making Your Days."**
3. **Producer / UPM / Line Producer**: Guardian of budget and logistics; the director must fight fiercely for artistic quality, yet understand budget constraints and master **"replacing money-burning VFX with creative blocking."**
4. **Script Supervisor**: The director's **external editorial brain and continuity goalkeeper** on set—maintains the Lined Script tracking every covered line, policing eyelines, left/right-hand props, wardrobe wear, elapsed story time, and the 180° axis.

### 1.2 Script Breakdown, Shooting Schedule & "Making Your Days" Algorithm
- **Rule of Eighths**: The scheduler breaks every scene down in `1/8`-page increments using the standard 11-color coding chart (Red = Cast, Blue = Extras, Green = Stunts, Orange = Special Effects, Yellow = Props, Purple = Wardrobe, Pink = Hair/Makeup, etc.) to generate each scene's **Breakdown Sheet**.
- **Stripboard & Out-of-Order Emotional Protection**: Films are always shot out of chronological order (**Out of Chronological Order**), grouped by **location, actor availability, and day/night blocks**.
  - **Efficiency Benchmarks**: Intimate drama/indie films shoot `3–5 pages/day`; heavy-industry action/VFX blockbusters shoot just `0.5–2 pages/day`; commercial micro-dramas/web series shoot `6–8+ pages/day`.
  - **Out-of-Order Emotional Protection Rule**: Because you may shoot the tragic finale at 9 AM and the romantic meet-cute at 2 PM, the director and script supervisor must keep **"Emotional Pre-Beat Anchor Cheat Cards"** beside video village, briefing actors on the exact emotional closing state of the chronologically preceding scene before rolling.
- **"Making Your Days" Time Budget & Shot-Cutting Triage Algorithm**:
  - Each standard camera/lighting setup consumes `25–45 minutes`. When daylight is dying at 4:00 PM with 4 setups still unshot, the director **never rushes all 4 sloppily**, but triages in strict priority order:
    1. **Protect Core Dramatic Beats (Must-Have Shots)**: Lock the 1 indispensable two-shot master advancing the plot + 2 peak close-up reaction shots;
    2. **Replace Cuts with Blocking (Oner Consolidation)**: Merge 3 planned separate setups into a single continuous shot where the actor walks into foreground close-up or the camera pans to bridge the beat;
    3. **Cut Purely Decorative Atmosphere Shots & Redundant OTS**, or offload establishing inserts and hand close-ups to **2nd Unit**;
    4. **The Martini Shot**: The final setup before wrap each day (so named because once it's in the can, the crew grabs a martini)—preserve peak unit focus to nail the final take before exhaustion sets in.

### 1.3 Five Pillars of Continuity & Alignment with `continuity-ledger.json`
1. **Prop State & Handedness** (liquid level in glasses, cigarette ash length, bloodstains, left/right hand grip);
2. **Wardrobe & Progressive Wear** (buttoned/unbuttoned state, rolled sleeve height, mud/tear progression);
3. **Exact Action-to-Word Cue** (which exact syllable triggers standing up or slamming the door);
4. **Eyelines & Axis Orientation** (screen-left/right dialogue sightlines and vertical camera height);
5. **Ambient Time & Light Sources** (exterior sun azimuth, background extra traffic paths, practical lamp on/off states).

---

## Part II · 8 Major On-Set Crisis Triage & Damage-Control Protocols

| # | Sudden On-Set Crisis | Industrial Damage-Control & Rescue Protocol |
|---|---|---|
| **1** | **Sudden downpour on exterior / Golden Hour sun vanishes early** | ① Immediately pivot to the prepped interior **Cover Set**; ② If the last 2 shots *must* finish today, **abandon all wides for stage/reshoots** and grab tight close-ups and reaction CUs in the remaining 10 minutes (shallow telephoto backgrounds are trivial to relight/match in DI). |
| **2** | **Severe schedule overrun threatening punitive Golden Hours overtime** | Immediately huddle with the 1st AD to drop redundant coverage; deploy **Two-Camera Cross-Shooting** to capture shot/reverse-shot simultaneously, or fold 3 setups into one blocked Oner. |
| **3** | **Lead actor freezes/melts down or two principals clash on set** | **Call "10-minute break—clear the set!" immediately.** Clear everyone out of the room except the director for a private 1-on-1 decompression and actionable verb reset (never scold an actor in front of 50 crew members). |
| **4** | **Hero prop breaks or wardrobe goes missing mid-schedule** | Script Supervisor checks prior footage; if not yet seen in wide shots, swap in a matching double and adjust blocking to mask; if already exposed, cover with a tight Insert or flag VFX for digital Paint-out. |
| **5** | **Fatal continuity error caught mid-shoot (apple jumps hands / wrong jacket back)** | Immediately test whether a **Cutaway / Reaction shot** can bridge the edit seam; if unbridgeable, shoot one `5-second` corrective pickup while lighting is still up—never gamble on "fixing it in post." |
| **6** | **Financier/Producer demands on-set rewrite of core plot or dialogue** | Politely take notes and shoot one **"Safety Alt Take"** satisfying the exec's note while protecting your original main take—**leave the final verdict to the editing room where cut footage speaks for itself!** |
| **7** | **Primary camera body or crane head suffers hardware failure** | Immediately switch to B-cam handheld or locked low-angle static framing and re-block around the rig—never keep a 100-person crew idle for over 20 minutes waiting on repairs. |
| **8** | **Severe AI generation gacha collapse / camera & character teleportation** | **Stop blind Text-to-Video / Image-to-Video slot-machine rolling immediately!** Fall back to **Mode 2 Blender Lit Color-Coded 3D Previs** to lock physical geometry trajectories and prop parent-child rigs, switching to V2V camera lock and splitting segments down to `3–5s`. |

---

## Part III · Hollywood VFX Supervision & Virtual Production Director Standards (VES Spec)

Per *The VES Handbook of Visual Effects*, a director who ignores physical VFX rules drags post-production into an infinite budget black hole and "plastic five-cent CGI."

### 3.1 Practical Effects vs. Pure CGI vs. Hybrid Augmentation Matrix
- **Shoot Contact Surfaces Practically Whenever Possible (Interactive Reality)**: Firelight flickering across skin, water spray soaking a collar, blast wind whipping hair—**CGI struggles most with simulating instantaneous light and physical force acting on real human skin**. Capture real **Interactive Light** and wind/debris blowers on set, then extend CG environments seamlessly in post.

### 3.2 Five Iron Laws of Greenscreen / Bluescreen Directing
1. **Greenscreen vs. Bluescreen Selection**: Use **Bluescreen** for bright daylight exteriors and shots containing green foliage or olive military uniforms (reduces green Spill); use **Greenscreen** for night interiors, blue denim, or cool-toned spacecraft (camera sensors sample the green channel at highest resolution with lowest noise).
2. **Eyeline Precision Law**: When actors address an invisible 20-meter-tall monster, never let them "stare into empty air and imagine"! Have VFX hold up a **high-vis tennis ball or laser pointer on a long pole at the exact computed perspective elevation**—and have an AD sweep the pole along the monster's animated flight path.
3. **Three-Piece Lighting Reference Capture (Chrome Ball / Gray Ball / HDRI)**: After wrapping each hero lighting setup, reserve 2 minutes for the VFX data wrangler to shoot an **18% Gray Ball** (calibrating key color temperature and contrast ratio) + **Mirror Chrome Ball** (360° reflection map) + **bracketed HDRI panorama + Lens Distortion Grid**. Without this kit, final CG will always look pasted on.
4. **Spill Control & Real Foreground Occlusion**: Keep the screen at least `3–4 meters` behind the actors to prevent green bounce from tinting hair edges; retain real physical foreground railings, glass, or dust motes whenever possible to anchor depth.
5. **Eight-Stage Industrial VFX Pipeline**: `Concept Art → Storyboard → Previs (rough timing) → Techvis (real crane math) → Stuntvis → Principal Capture → Postvis (editorial temp comp) → Final VFX`.

### 3.3 LED Volume / Virtual Production (ICVFX) Field Rules
- When shooting against a curved real-time Unreal Engine LED wall (*The Mandalorian* style), mount spatial camera trackers for real-time parallax;
- **Director Taboos**: ① Never place subjects too close to the LED wall (causes pixel-grid **Moiré**; keep wall distance and soften with shallow DoF); ② Practical foreground props, dirt, and floor textures must match the virtual horizon seamlessly in color and roughness.

### 3.4 Five Budget-Black-Hole VFX Traps to Avoid
❌ Shooting mountains of useless greenscreen without Previs; ❌ Saying "we'll figure out the camera angle in the computer later" (changing virtual camera perspective breaks the perspective of all live-action plates); ❌ Letting wisps of hair blow across backlit smoke without rim separation; ❌ Shooting mirror-chrome costumes with zero HDRI capture; ❌ Sending hundreds of uncut shots out for final VFX before **Picture Lock**.

---

## Part IV · Blender Lit Color-Coded 3D Previs & Mode 2 V2V Toolchain Spec (v3.1)

*(Preserves 100% losslessly Chapter 6 of Knowledge Base `01` and the `blenderwright` MCP toolchain, upgraded to v3.1 `BLENDER_EEVEE` lit color-coded previs standards)*

## Chapter 6 · Blender 3D Previs Production Specifications

Before invoking video generation foundation models (`Seedance 2.5` / `MAGI-2` / `Kling 4.0`), building a **Lit Color-Coded 3D Camera Reference Previs** in Blender permanently cures AI's chronic failures of "wandering cameras, hallucinated perspective, teleporting actors, and vanishing hand props."

### 6.1 Spatial Scale & Color-Coded Proxy Asset Iron Laws
- **Real-World Physical Scale (`1 Blender Unit = 1 meter`)**: Character proxy rigs stand uniformly at `1.75 m` tall (shoulder width `0.45 m`, minimal articulated head/torso/limb blocks clearly distinguishing front facing and eyeline direction); tables stand `0.75 m` high; doors measure `0.9 m wide × 2.1 m tall`.
- **High-Contrast Color-Coded Proxy Materials (v3.1 Lit Previs Standard)**: Walls/floors use matte light-neutral gray (`#B8BCC2`); Lead Character A uses cool slate-blue (`#5B7C99`), Character B uses warm terracotta (`#A67B68`); key hero props use high-visibility solid blocks (e.g., red apple `#B83B3B`) so silhouette, blocking, and spatial separation read unmistakably under directional lighting—never leave an entire scene in flat, unlit gray clay where characters melt into walls.
- **Prop Parent-Child Anti-Drop Lock**: Handheld props must be bound to the corresponding character proxy's left/right hand anchor via `parent_objects`, moving rigidly with the character and never detaching unless unparented/keyframed at the exact script-designated drop frame.

### 6.2 Timeline, Focal Length & Standard `blenderwright` MCP Toolchain
- **Exact Frame-Count Formula**: Uniformly use cinema `24 fps`; `Total Frames = round(PONY_duration_seconds × 24)` (e.g., a 5-second beat = frames `1..120`), matching downstream editorial timecode 100% frame-for-frame.
- **Sensor & Focal-Length Lock**: `set_camera_property(property="sensor_width", value=36.0)`, then set `lens` to the exact millimeter focal length specified in Chapter 2 (e.g., `24mm` = `84°` horizontal/diagonal FOV reference), and lock gaze focus via `point_camera_at` or a target `Empty`; choose `BEZIER` keyframe interpolation (ease-in/ease-out) or `LINEAR` (mechanical constant-speed dolly).
- **Core `blenderwright` Execution Chain**:
  1. `set_units` / `set_frame_range(start=1, end=duration*24)`
  2. `create_object` to block room geometry, FG/MG/BG depth obstacles, character proxies, and prop geometry
  3. `create_material` / `assign_material` to assign distinct color-coded matte/semi-matte materials
  4. `parent_objects` to bind handheld props; `insert_keyframe` + `set_interpolation` (or `create_curve` + `create_animation_path`) to animate character blocking and camera trajectory
  5. `create_camera` / `set_camera_property(lens, sensor_width)` / `set_active_camera` / `point_camera_at`
  6. `create_light` to add at least 1 clearly angled directional key light (plus optional subtle rim/fill) so proxies cast crisp directional shadows, ground contact occlusion, and readable contrast ratios
  7. `set_render_engine(engine="BLENDER_EEVEE")` (v3.1 standard lit color-coded previs engine delivering genuine EEVEE shadows, lighting contrast, and spatial clarity—replacing unlit flat viewport clay passes; or `BLENDER_EEVEE_NEXT` on Blender 4.2+) → `set_render_resolution` (matching target aspect ratio, e.g., `1280×720` or `1280×540` `21:9`) → `render_video(container="MPEG4", quality="MEDIUM")` to export `.mp4`.
- **Practical AI Video Platform Delivery (Mode 2 · V2V Four-Piece Deliverable Kit)**: Under Mode 2 (On-Demand Highlight 3D Previs), video generation upgrades from pure T2V/I2V to **Video-to-Video (V2V)**. `05-cinedance-director` must read both `07-cinematographer-blender` control prompts and timing sheets when authoring V2V prompts, ensuring camera motion, focal length, framing, and sub-second beat cuts **follow the 3D previs video 100%**. When generating, the operator must assemble all four items: ① the lit color-coded Blender reference video `previs_SXX.mp4` (motion/camera reference track); ② the V2V prompt aligned 1:1 to the previs framing and timing; ③ `LIRA` static character/environment/prop asset plates; ④ optional SFX, score, or voice reference. State explicitly in the prompt: *"Follow the 3D previs reference video's camera trajectory, spatial depth, lighting direction, and actor beat timing 100%, replacing all proxy geometry surfaces 100% with the static photorealistic reference assets."*
