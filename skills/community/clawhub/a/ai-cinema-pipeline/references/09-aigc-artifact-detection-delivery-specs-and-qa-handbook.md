# 09 · AIGC Artifact Detection, Technical Delivery Specifications & QA Acceptance Handbook
> **Director Skill Knowledge Base · Vol. 09 (`ai-artifacts` QC Standards × `tech-specs` Multi-Platform Delivery Matrix × 2026 Model Red Lines)**
>
> **Scope & v3.1 Alignment**: This volume directly governs the Chief Director's (`chief-director`) hard-gate rulings at **Gate 5 (Asset & 3D Previs Screening)** and **Gate 8 (Master Delivery Acceptance)**, providing industrial-grade troubleshooting and delivery specifications across `03-lira-image`, `05-cinedance-director`, `07-cinematographer-blender`, `04-acting-system`, `06-cine-score-composer`, and `08-editor-editroom`. Per **v3.1 top-level overrides**, all legacy platform names (`Soul 2.0`, `Soul Cinema`, `AI Cast`) are superseded by `Seedream 5.5` / `Nano Banana Pro (NB2)` / `Midjourney`, and fragmented intermediate `.md`/`.json` files are consolidated into the clean 2-file production delivery (`{Project}_Screenplay.docx` + `{Project}_AI_Production_Master.xlsx`, 8 sheets), with `PROJECT-MEMO.md` generated standalone only on user request.

---

## Part 1 · Multimodal AIGC Artifact Detection & Targeted Repair Directive Library (`ai-artifacts`)

In an AI cinema production pipeline, any asset failing a **P0 Blocker check** in this catalog is strictly barred from entering the `08-editor-editroom` timeline. Every repair order must be dispatched to the responsible craft skill using the **5-Element Format**: **"Location + Artifact Code + Technical Basis + Actionable Repair Command + Acceptance Criteria."**

### 1.1 Class A · Static Frame & Character-Sheet Artifacts (Owned by `03-lira-image`)
Supported Models (v3.1 Routing): `Seedream 5.5` (primary photoreal / sheets / RGBA props), `Nano Banana Pro (NB2)` (precision photoreal & text rendering), `Midjourney` (stylized creative concepts), `GPT Image 2.6` (micro surgical inpainting), `FLUX.2` (multi-image physical compositing).

| Artifact Code | Typical Visual Symptom | Severity | Detection Method | Targeted Repair Command Template (Dispatch to `03-lira-image`) |
|---|---|---|---|---|
| **IMG-01** | **Finger / Limb Deformities**: Six fingers, severed digits, palm fused to prop, mismatched arm lengths | **P0** | Zoom to 200% and inspect grip contact zones and knuckle joints | `Invoke GPT Image 2.6 / Seedream 5.5 localized inpaint on hand region: enforce exact 5-digit anatomy, thumb clamped along upper rim of @PROP_XX, remaining four fingers wrapping naturally around grip; zero finger penetration through prop surface.` |
| **IMG-02** | **Dead-Fish Eyes / Cross-Eyed Gaze**: Misaligned pupils, missing corneal catchlights, wax-figure stare | **P0** | Inspect both eyes at 100% zoom comparing iris vectors and specular catchlights | `Subtly adjust dual-pupil convergence 15° toward frame-left foreground target; add authentic practical window catchlights on corneas; preserve fine periorbital skin texture and forbid airbrushed smoothing.` |
| **IMG-03** | **Garbled Text & Signage**: Alien gibberish on street signs, newspapers, or phone screens | **P0** (Close-Up) / **P1** (Blurred BG) | Scan every frame-visible text string and brand mark | `Run Nano Banana Pro (NB2) precision text inpaint over signage zone specifying exact typography style, verbatim string, and perspective plane; for out-of-focus background signs, deepen shallow DOF blur.` |
| **IMG-04** | **Perspective & Lighting Paradox**: Floating objects lacking contact shadows; two characters casting shadows in opposite directions | **P0** | Audit ground contact points (Contact Shadow / AO) and primary Key Light azimuth | `Paint realistic ambient occlusion contact shadow beneath shoes/prop base; unify Key Light across all subjects to 45° frame-right-front warm key; erase contradictory left-side cast shadows.` |
| **IMG-05** | **Greasy AI Skin / Oversaturated Plastic Look**: Waxy airbrushed skin, milky gray-pink shadows | **P1** | Check highlight roll-off and micro-pore skin noise | `Reduce saturation 15%, crush black floor contrast, inject fine 35mm film grain and natural skin pores/imperfections; strip beauty-filter soft glow.` |
| **IMG-06** | **White Halos / Jagged Edges on RGBA Transparent Props** (`Seedream 5.5` assets) | **P1** | Composite transparent asset over a dark slate background to spot edge fringing | `Re-export native RGBA alpha channel or apply 2px edge choke/defringe while preserving physical refraction on semi-transparent glass/smoke.` |

---

### 1.2 Class B · Generative Video Motion Artifacts (Owned by `05-cinedance-director`)
Supported Models: `Seedance 2.5` (primary recommendation), `MAGI-2`, `Kling 3.0 / 4.0`, `MiniMax H3`, `Veo 3.1`, `Sora 2`, `Runway Gen-4.5`.

| Artifact Code | Typical Dynamic Symptom | Severity | Detection Method | Targeted Repair Command Template (Dispatch to `05-cinedance-director`) |
|---|---|---|---|---|
| **VID-01** | **High-Frequency Flickering**: Clothing weaves, brick walls, and background foliage twitching wildly frame-to-frame | **P0** | Play continuously at 0.5x speed watching high-frequency textures | `Strip dense micro-texture adjectives from prompt and switch to broad, clean tonal fabric surfaces; on Kling/Runway, lock start-frame reference and lower motion amplitude weight.` |
| **VID-02** | **Mid-Shot Object / Limb Morphing**: Arm melting into trench coat during turn; coffee cup morphing into a phone | **P0** | Extract a 5-frame start/mid/end grid via Editroom `look_at_media` or `ffmpeg` | `Trigger dual start+end frame locking or split into shorter 3–5s atomic clips; insert a physical occlusion wipe before peak motion or escalate to on-demand Mode 2 Blender previs V2V shape locking.` |
| **VID-03** | **Mid-to-Late Attention Collapse**: First 2 seconds look stellar, then from second 3 onward the actor freezes blankly or motion derails | **P0** | Audit prompt length against target platform sweet spot and hard ceiling | `Run check_prompt_budget.py and apply 4-Level Lossless Compression; slice action beats explicitly into 0–2s / 2–5s windows inside platform sweet spot (e.g., Seedance <= 900 CN chars / sweet spot).` |
| **VID-04** | **Gravity & Fluid Physics Failure**: Raindrops floating upward, skating footsteps with no ground friction, blood hovering mid-air | **P0** | Inspect foot-to-ground contact friction and falling fluid vectors | `Inject physical gravity hard-locks: "boots plant firmly onto wet asphalt kicking fine water spray, raindrops accelerate vertically under gravity, coat hem trails with realistic inertial lag"; ban slow floating.` |
| **VID-05** | **Lip-Sync & Cadence Drift** | **P0** (Frontal CU) / **P1** (Profile) | Mute audio and count mouth openings against spoken syllable cadence | `Route frontal speaking close-ups to native audio-video models (Seedance 2.5 / MAGI-2), or pivot to rear/OTS shoulder occlusion to avoid exposed frontal lip-sync.` |
| **VID-06** | **Unmotivated Jello Wobble & Erratic Camera Drift** | **P1** | Inspect vertical architectural edges for rolling-shutter jello warp | `Explicitly lock "locked-off tripod static / constant-velocity linear dolly track"; purge vague triggers like "dynamic cinematic camera" or "wild sweeping motion."` |

---

### 1.3 Class C · Cross-Shot Continuity & Identity Consistency Artifacts (Linked to Sheet 1 States & Ledger)

| Artifact Code | Cross-Shot Continuity Break | Severity | Detection Method | Targeted Repair & Prevention Protocol |
|---|---|---|---|---|
| **CON-01** | **Cross-Cut Face Swap / Wardrobe Drift**: `@HERO1` switches hairstyle or collar cut between Shot A and Shot B | **P0** | Place Shot A tail frame and Shot B head frame side-by-side | `Bind the exact same @HERO1 LIRA turnaround sheet and standardized wardrobe anchor at the head of the prompt; run validate_video_prompt.py to verify @TAG integrity.` |
| **CON-02** | **Vanishing Hand Prop or Left/Right Hand Swap (`DROPPED_PROP`)** | **P0** | Run `validate_master_xlsx.py` / `validate_continuity.py` + audit `Incoming / Outgoing State` | `Head-frame state must explicitly lock "left hand still grips half-bitten @PROP_APPLE"; if previous shot never showed setting it down, strictly forbid empty hands in next shot.` |
| **CON-03** | **Wound / Stain Instant Reset (`PHYSICAL_STATE_RESET`)** | **P0** | Cross-check against `Vol. 02` Costume Degradation stages (Stage 1 -> Stage 3) | `Explicitly carry cumulative damage into the prompt (e.g., "left shirt shoulder torn, blood-soaked and clinging to skin"); never copy-paste clean initial turnaround text.` |
| **CON-04** | **Same-Scene Color Temperature / Contrast Jump**: Shot A is cold cyan night, reverse Shot B jumps to warm tungsten | **P0** | Compare shadow hue and key-light azimuth across adjacent cuts | `Enforce unified Kelvin color-temperature lock (e.g., 4300K overhead fixture) in 05 prompt; minor generated color drift is batch-matched via 08 Editroom set_grade.` |
| **CON-05** | **Spatial Axis & Screen Direction Teleport (`SPATIAL_JUMP`)** | **P0** | Audit `180°` axis side and left/right facing vectors | `Horizontally mirror usable footage if zero text appears in frame, or insert a neutral on-axis bridge shot in 02/08 before regenerating.` |

---

### 1.4 Class D · On-Demand Mode 2 Blender 3D Previs & V2V Artifacts (`07` + `05`)

| Artifact Code | Mode 2 Specific Symptom | Severity | Detection Method | Targeted Repair Protocol |
|---|---|---|---|---|
| **V2V-01** | **Blender Scale Distortion / Mesh Clipping** | **P0** | Inspect viewport screenshots (`capture_viewport`) and geometric contact anchors | `Enforce strict 1 BU = 1 m scale in 07 (character 1.75 m, door 0.9 x 2.1 m); props must use parent_objects bound to hand anchor; re-export previs_SXX.mp4.` |
| **V2V-02** | **Sensor / Focal Length FOV Mismatch**: Previs is 24mm wide while V2V prompt requests 18° telephoto | **P0** | Compare `previs_spec.json` mm value against 36mm full-frame FOV conversion table | `Lock 05 prompt Diagonal FOV directly from 07 Blender sensor_width=36.0 and lens mm; strictly forbid 05 from altering focal length independently.` |
| **V2V-03** | **V2V Camera Path / Beat Timing Drift (#23 Risk)** | **P0** | Overlay previs MP4 against V2V output second-by-second | `Increase V2V reference video weight and declare in sentence 1: "100% lock @PREVIS_SXX camera trajectory and second-by-second beat timing; zero added or omitted camera moves."` |
| **V2V-04** | **Residual Gray-Model / Clay Surface Bleed (#24 Risk)** | **P0** | Inspect skin and walls for flat matte gray-shader sheen | `Explicitly mandate in 05 prompt: "Replace 100% of blocked geometry surfaces with @HERO1/@LOC photorealistic textures, natural human skin pores, physical lighting, and real lens DOF."` |

---

### 1.5 Class E · AI Audio, Voiceover & Score Artifacts (`04` + `06` + `08`)

| Artifact Code | Audio Symptom | Severity | Detection Method | Targeted Repair Protocol |
|---|---|---|---|---|
| **AUD-01** | **Robotic Vocoder Artifacts / Cross-Scene Timbre Drift** | **P0** | A/B compare vocal spectrum and timbre of same character across scenes | `Verify 04-acting-system 35–70 word/char locked voice-timbre descriptor was pasted verbatim; regenerate line or apply locked voice-clone reference.` |
| **AUD-02** | **Suno / Udio Score Injects Gibberish Phantom Vocals** (violating instrumental lock) | **P0** | Audition full track for vocal-band frequencies clashing with dialogue | `Confirm prompt includes strict "instrumental, no vocals, zero singing" tags and zero real composer names; regenerate pure instrumental stem.` |
| **AUD-03** | **Score Clashes With Dialogue Midrange / Missing Silence Spot** | **P1** | Check 1–4 kHz masking and vocal intelligibility | `Duck music gain_db in 08 Editroom (-10 to -15 dB under dialogue); execute split_clip + fade_out cleanly at pre-climax Silence Spot.` |
| **AUD-04** | **Room-Tone Dropouts at Cut Seams / True Peak Clipping** | **P0** (Clipping) / **P1** (Dropouts) | Verify True Peak <= -1.0 dBTP and listen for "vacuum deafness" at splices | `Lay continuous Room Tone bed across Track A2 as invisible sonic mortar; apply limiter capped at -1.0 dBTP and normalize to target LUFS (e.g., -14 LUFS).` |

---

### 1.6 Gate 5 Generation QC: "Three-Round Reroll Stop-Loss Decision Tree"
To prevent burning infinite generation credits fighting a single stubborn shot, **Gate 5 imposes a hard cap of 3 generation rounds per shot**:
- **Round 1 Fails**: Diagnose exact artifact code (e.g., `VID-03` or `IMG-01`), refine physical lock words, compress prompt length, or change seed and regenerate.
- **Round 2 Fails**: Escalate control—(1) Add start + end keyframe image anchors; (2) Switch to a peer model better suited to that motion profile (e.g., long action choreography -> `Seedance 2.5` / `MAGI-2`, precision localized fix -> `GPT Image 2.6`); (3) **Escalate from standard Mode 1 directly to Mode 2 (build a fast 5s Blender EEVEE previs and run V2V)**.
- **Round 3 Still Fails**: **Strictly forbid blind rerolling!** `chief-director` immediately activates storyboard **Plan B** (pivot to OTS shoulder occlusion, reaction close-up, or off-screen Foley implication instead of a high-failure wide frontal shot), or escalates to the user (Producer) for a Final Cut scope adjustment.

---

## Part 2 · Hollywood & New-Media Technical Delivery Specifications Matrix (`tech-specs`)

### 2.1 Omnichannel Deliverable Technical Parameter Matrix (Mandatory Gate 8 Sign-Off Baseline)

| Distribution Channel | Resolution & Aspect | Frame Rate (FPS) | Codec & Color Space | Bitrate & Container | Audio Loudness & True Peak (LUFS / dBTP) | Safe Zones & Subtitle Specs |
|---|---|---|---|---|---|---|
| **Theatrical / Festival DCP** | 4K `4096×2160` (1.85 / 2.39)<br>or 2K `2048×1080` | **24.000 fps** (true 24p) | JPEG 2000 12-bit<br>XYZ / DCI-P3 | 250 Mbps MXF (SMPTE DCP) | **-23 / -24 LUFS** (Dialogue-gated `-24 LKFS`)<br>True Peak **<= -1.0 dBTP** | 5.1 or Dolby Atmos mix; supply external timed XML / SRT subtitle sidecar |
| **Broadcast / Long-Form Streaming Master** | 4K UHD `3840×2160`<br>or `1920×1080` | `23.976 / 24 / 25 fps` | ProRes 422 HQ or HEVC 10-bit<br>Rec.709 (SDR) / Rec.2020 (HDR) | ProRes 180+ Mbps / H.265 40+ Mbps | **-23 LUFS** (EBU R128)<br>or **-24 LKFS** (ATSC A/85)<br>True Peak **<= -1.0 dBTP** | Deliver `5.1` + `2.0 Stereo` + `M&E` (Music & Effects international stem) |
| **YouTube / Bilibili / Landscape Web** | 4K `3840×2160` or `1080p`<br>(16:9 or 21:9 cinema scope) | `24 / 30 / 60 fps` | H.264 / HEVC High Profile 4:2:0 8/10-bit<br>**Rec.709 Gamma 2.4** | 4K: `35–45 Mbps`<br>1080p: `15–20 Mbps`<br>MP4 / MOV | **-14 LUFS (+/- 1 LU)**<br>True Peak **<= -1.0 dBTP** | Keep burned-in or soft captions clear of bottom 10–15% scrub-bar zone |
| **TikTok / Douyin / Xiaohongshu / Vertical Micro-Drama** | **`1080×1920`** (strict 9:16) | `24 / 30 fps` | H.264 High Profile<br>Rec.709 | `12–20 Mbps` MP4 | **-14 LUFS (+/- 1 LU)**<br>True Peak **<= -1.0 dBTP** | **Bottom 22%** and **Right 15%** strictly clear of platform UI buttons; keep eyes on upper third line |
| **Mobile / Podcast Narrative Video** | `1080×1920` or `1920×1080` | `24 / 30 fps` | H.264<br>Rec.709 | `10–15 Mbps` MP4 | **-16 LUFS (+/- 1 LU)**<br>True Peak **<= -1.0 dBTP** | Optimize phone-speaker & earbud midrange clarity (high-pass roll-off below 60 Hz) |

---

### 2.2 2026 Generative Platform Prompt Budget Hard Red Lines & Automated Validation Matrix
Before Gate 4 (Prompt Sealing & Previs Delivery) sign-off, every prompt must satisfy `check_prompt_budget.py` thresholds (derived from `00-cinema-pipeline` empirical benchmarks):

| Domain / Platform | Recommended Sweet Spot *(CN Chars / EN Words Equiv.)* | Hard Ceiling *(Exceeding Triggers P0 Kickback -> 4-Level Compression)* | Required Automated Validator |
|---|---|---|---|
| **Seedance 2.5** | `450–900 CN chars` *(~180–360 EN words; up to 900–1,800 CN chars for complex 12-block multi-beat)* | `<= 1,500 CN chars` *(or <= 2,000 strict multi-beat ceiling per 05 v3.1)* | `validate_video_prompt.py --platform seedance2.5` |
| **MAGI-2** (Sand.ai) | `500–1,000 CN chars` *(~200–400 EN words)* | `<= 1,600 CN chars` *(~650 EN words)* | `validate_video_prompt.py --platform magi2` |
| **Kling 3.0 / 4.0** | `350–650 CN chars` *(~140–260 EN words)* | `<= 900 CN chars` *(~360 EN words)* | `validate_video_prompt.py --platform kling4` |
| **MiniMax H3 / 2.3** | `350–650 CN chars` *(~140–260 EN words)* | `<= 900 CN chars` *(~360 EN words)* | `validate_video_prompt.py --platform minimax_h3` |
| **Google Veo 3.1 / Sora 2** | `250–500 CN chars` *(~100–200 EN words)* | `<= 650 CN chars` *(~260 EN words)* | `validate_video_prompt.py --platform veo3.1 / sora2` |
| **Runway Gen-4 / 4.5** | `120–300 CN chars` *(~50–120 EN words)* | `<= 450 CN chars` *(~180 EN words)* | `validate_video_prompt.py --platform runway4.5` |
| **Static T2I / Localized Inpaint** | `200–450` / `150–400 CN chars` *(~80–180 / 60–160 EN words)* | `<= 650` / `<= 550 CN chars` | `check_prompt_budget.py` |
| **Acting Master / Beat / Voice Timbre** | `220–320` / `90–150` / `35–60 CN chars` *(~90–130 / 40–65 / 20–45 EN words)* | `<= 350` / `<= 180` / `<= 70` | Verbatim voice-lock & playable-verb audit (zero banned emotion words) |
| **Suno v5.5 / Udio Score** | `80–200 chars` *(Style prompt)* | `<= 400 chars` (Udio `<= 380` / Suno v5.5 Style field `<= 1,000 chars` with front-loaded weights) | Audit strict instrumental lock & zero real composer names |

> **Note on Bilingual Prompt Counting**: When operating in English production mode, apply the English word/token equivalents shown above (approx. `1 EN word ≈ 2.5 CN chars` of attention-window density) alongside `check_prompt_budget.py` character/word limits so mid-to-late clip attention collapse (`VID-03`) never occurs.

---

### 2.3 Gate 8 Final Sign-Off Standard Project Directory, File Naming & Archival Checklist

> **v3.1 Production Simplification Override**: During active AI pre-production and prompting (Stages 1–4), v3.1 strictly enforces the clean **2-File Core Delivery** inside the project workspace (`{Project}_Screenplay.docx` + `{Project}_AI_Production_Master.xlsx` 8-Sheet workbook, plus optional standalone `PROJECT-MEMO.md` only when requested by the user)—superseding legacy intermediate `cinecut_plan_31col.xlsx` or standalone `continuity-ledger.json` clutter. Once media generation and optional `08-editor-editroom` finishing conclude at **Gate 8**, final archival masters are organized into the following distribution package (zero missing items permitted):

```text
{project_root}/
├── {Project}_Screenplay.docx             # Locked formatted screenplay (v3.1 primary deliverable 1)
├── {Project}_AI_Production_Master.xlsx   # 8-Sheet Master Production Workbook (v3.1 primary deliverable 2: Shots, Cast/Acting, Locations, Props, Visuals, Edit/Timeline, Score/Foley, Coverage/Continuity)
├── PROJECT-MEMO.md                       # (Optional, standalone on user request) Real-time progress & pitfall memo
├── DIRECTOR-MEMORY.md                    # (Optional L3 archival log) Director's Statement summary, Money Shots, G0–G8 ruling ledger
├── 01_script/
│   └── directors_statement.md            # G0 Director's Statement & Visual Rulebook
├── 02_plan_and_storyboard/
│   └── storyboard_and_floorplan/         # Overhead floor plans & visual boards (if exported separately)
├── 03_assets_and_previs/
│   ├── lira_assets/                      # @HERO / @LOC / @PROP turnarounds & RGBA transparent assets
│   └── blender_previs/                   # (On-demand Mode 2) previs_SXX.mp4 + .blend + previs_spec.json
├── 04_generated_footage/
│   └── raw_clips/                        # G5-approved raw generated video/audio clips
├── 05_post_and_audio/
│   ├── score_brief_and_tracks/           # Score Brief + A1–A4 Stems (Dialogue / Ambience / Foley / Music)
│   └── editroom_project/                 # (Optional Editroom post) Editroom project file & color grade log
└── 06_deliverables/
    ├── {Project}_Master_Clean.mp4        # Textless clean master (verified resolution/FPS/color/LUFS)
    ├── {Project}_Master_Sub.mp4          # Final master with QC-verified burned-in subtitles
    ├── {Project}_Subtitles.srt           # Standalone timecoded subtitle file
    └── copyright_and_ai_manifest.md      # Models used, fonts, audio licensing & compliance manifest
```

> **Naming Iron Law**: Filenames like `final_final_v3_REAL_FINAL.mp4` are strictly forbidden! Always use `{ProjectName}_{DeliverableType}_v{Major}.{Minor}_{YYYYMMDD}.{ext}`. Timeline clip IDs must align 1-to-1 with `F001...` / `E001...` / `S01...` shot codes in `{Project}_AI_Production_Master.xlsx`.
