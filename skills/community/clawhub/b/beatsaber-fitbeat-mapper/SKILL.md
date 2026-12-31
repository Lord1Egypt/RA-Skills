---
name: beatsaber-fitbeat-mapper
description: >-
  End-to-end Beat Saber v3.3 Hard / Expert FitBeat / Expert+ FitBeat & Dance-Tech mapping
  playbook for Quest 3 standalone (1.40.8) and BeatSaver release. Covers direct audio
  listening, sub-millisecond BPM/phase alignment, dropout-free linear Vorbis (.egg) encoding,
  vibe-first choreography, automated v5 Viterbi playability linting, Hard/Expert tier
  polishing, 3D video+audio review, and zero-prompt Windows MTP Quest 3 pushing with
  SongCore cache eviction.
---

# Beat Saber FitBeat & Dance-Tech Mapper Playbook

An iterative mapping playbook built through direct analysis of top community Beat Saber maps, indirect study of community mapping literature, and repeated hands-on Quest 3 (`1.40.8`) headset playtesting.

> **Reference material:** Detailed rule tables, ScoreSaber/BeatLeader criteria, banned-pattern geometry, curated human-map benchmarks, and lighting templates live in [`references/expert_rules_and_corpus.md`](references/expert_rules_and_corpus.md). Read it before authoring a new song.
>
> **Included runnable toolkit in [`scripts/`](scripts/):**
> - [`scripts/bs_engine.py`](scripts/bs_engine.py) — Composable Beat Saber v3.3.0 map builder (`BeatmapV3`, FitBeat walls, ribbons, chains, windows, lighting, mirroring).
> - [`scripts/bs_linter_v5.py`](scripts/bs_linter_v5.py) — Viterbi global parity solver, strict musical grid check, audio beat-phase & onset support audit, cross-tier spread check (`lint_set()`), crouch/wall/bomb/chain/vision-block validation.
> - [`scripts/bs_tier_polish.py`](scripts/bs_tier_polish.py) — Post-build tier polisher that leaves `ExpertPlus` 100% untouched while smoothing `Expert` climax crossovers/angles, filling `Hard` chorus gaps, and shaping the human diagonal ladder (`Hard ~26% -> Expert ~40% -> Expert+`).
> - [`scripts/push_to_quest3.ps1`](scripts/push_to_quest3.ps1) — Zero-prompt Windows MTP Quest 3 pusher with stale-folder pruning and automatic `SongCore\CachedSongData.json` eviction.

---

## 1. End-to-End Song Workflow (One Bespoke Song at a Time)

1. **Listen Directly & Define the Story First `[Playtest]` `[obezeq]`:**
   - Convert the audio to lightweight mono MP3 and **actually listen end-to-end** (never map from RMS energy curves alone!). Verify the exact recording/version and map real vocal syllables, bass drops, clap-alongs, and phrasing changes.
   - Write a **3-5 sentence emotional/narrative arc**: identify the **signature Hook gesture**, the **ONE defining 8-15s Climax**, the **cracking bass-drop choruses**, and the **primary musical layer per section** (vocals vs. drums vs. lead riff).

2. **Sub-Millisecond Phase Lock & Dropout-Free Linear Vorbis `.egg` `[Playtest]` `[Linter-v5]`:**
   - Lock exact BPM (`<= 12ms` offset, `<= 15ms` drift across thirds) via `bs_linter_v5.beat_phase()` and confirm the downbeat by ear. Never use `_songTimeOffset`.
   - **CRITICAL — NEVER use dynamic `ffmpeg loudnorm` on loud pop/EDM/Bollywood masters!** Single-pass or dynamic `loudnorm` can carve sudden `-10 to -24 dB` silent dropout pockets into loud songs.
   - Instead, encode from lossless `.flac`/`.wav` using **pure linear peak normalization** (2-step linear gain pass so the **decoded Vorbis stereo peak** lands safely at `-0.8 to -1.2 dBFS`, strictly `< -0.5 dBFS` with zero dynamic ducking).
   - **MANDATORY `-vn` encode** (embedded cover art muxes a Theora video stream at `index=0` and crashes Quest 3's Unity Ogg loader):
     ```bash
     ffmpeg -y -v error -i aligned.wav -vn -map 0:a:0 -map_metadata -1 -ar 44100 -ac 2 -c:a libvorbis -q:a 6 -f ogg song.egg
     ```
   - **`ffprobe`-verify** `0,vorbis,44100,2`, check decoded Vorbis peak `< -0.5 dBFS`, check windowed RMS diff vs lossless source (`max_dip > -1.0 dB` across the entire song), and verify `bs_linter_v5` `note_support >= 1.5x` (target `2.3x-3.4x`).

3. **Strict Beat Grid & Unified-Tier Downmapping `[Linter-v5]` `[BSMG]` `[Corpus-77]`:**
   - **100% STRICT MUSICAL GRID:** Place notes ONLY on exact fractions (`1/4`, `1/2`, `1/3`, `1/6`, `1/8`). **NEVER** nudge timestamps (`0.22`, `0.35`) to dodge a linter check — fix the pattern instead.
   - **Unified rhythm-with-priority phrases:** Define each musical phrase once with `min_tier` (`Hard=0`, `Expert=1`, `ExpertPlus=2`, dropping even `UP+DOWN` pairs on lower tiers) so Hard & Expert hit the **exact same musical sounds** (`100%` beat-time nesting `Hard <= Expert <= ExpertPlus`) with smooth `10-40%` swings/s steps (`v5.lint_set()`).
   - **Rich human vocabulary (`ExpertPlus`):** Target **`>= 60` distinct `(c,x,y,d)` shapes**, **`>= 50-55%` unique 4-swings**, **`8-15%` ergonomic horizontal cuts** (`DL->RIGHT`, `UR->LEFT`, `DR->LEFT`, `UL->RIGHT` = `45 deg` turn), **`<= 25-30%` straight `DOWN`**, and **climax-exclusive moves** (wide crossovers, held glowing Arc in one hand + moving counter-rhythm in the other) while holding back density in verses so the **ONE true climax reigns supreme**.
   - **Post-build Hard & Expert Polish (`scripts/bs_tier_polish.py` — leaves `ExpertPlus` 100% untouched!):**
     - **Expert Climax Smoothing:** Keep Expert speed, ribbons, chains, and full FitBeat walls (including corner squats on Expert FitBeat), while pulling non-dodge cross-lane notes back to home lanes (`L in {0,1}`, `R in {2,3}`) and smoothing awkward fast horizontal/cross-body angles so Expert feels fair, not Expert+.
     - **Hard Active-Chorus Gap Filling:** Scan for Hard-only gaps `>= 1.35s` where Expert has notes inside and fill them with parity-preserving pairs strictly on existing Expert beat timestamps (`100%` nesting preserved, respecting crouch walls and Hard's `225ms` speed floor).
     - **Human Diagonal Progression Ladder:** Straighten routine verse/dodge diagonals (`UL/UR -> UP`, `DR/DL -> DOWN`) on **Hard (`~26%` diagonals)** and **Expert (`~40%` diagonals)** while preserving diagonals on ribbons, chains, windows, and peak accents — preventing an inverted ladder where Hard ends up more diagonal than Expert+.
   - Compute exact HJD offset per song/difficulty via `offset_for_rt(bpm, njs, rt_ms)` (never copy offsets across BPMs).

4. **Hand-Made Lighting, Safe Environments & Contrasting Palette `[BSMG]` `[Playtest]`:**
   - Left saber warm/red-adjacent; Right saber cool/blue-adjacent; **Wall color MUST be a distinct contrasting hue far from BOTH sabers** (never red walls with red blocks). Write **both** `Info.dat` v2.1.0 `_colorSchemes` AND difficulty `_customData` colors (zero Chroma required on Quest 3 `1.40.8`).
   - **Environment Safety (Quest 3 `1.40.8`) `[Playtest]`:** When authoring v2 `basicBeatmapEvents` (`lightColorEventBoxGroups: []`), **NEVER** pick v3-GLS-only environments (`WeaveEnvironment`, `PyroEnvironment`, `TheSecondEnvironment`, `EDMEnvironment`, etc.) — they render **pitch black**! Also avoid 360-degree `GlassDesertEnvironment` for Standard forward-facing maps. Use proven v2-lit forward-facing stages: `BigMirrorEnvironment`, `DragonsEnvironment`, `KaleidoscopeEnvironment`, `OriginsEnvironment`, `TimbalandEnvironment`, `TriangleEnvironment`, `NiceEnvironment`.
   - One dominant color per section, blackout `0.5-1.0b` before drops -> `1/16b` back-to-front burst stagger, deliberate OFFs, `>= 1` event/beat avg, zero strobes (`>= 1/4b`).

5. **Automated v5 Pre-Flight Linter (`bs_linter_v5.py`) & Pack Uniqueness Gate — MUST Pass 0 Hard Errors `[Linter-v5]` `[AV-Review]` `[MC]` `[BSMG]` `[BL]`:**
   - Run `python scripts/bs_linter_v5.py maps/<slug>` (with `song.egg` + `lint_set()` cross-tier audit) enforcing Viterbi global parity, strict grid, audio offset (`<= 12ms`) & onset support (`>= 1.5x`), `100%` `Hard <= Expert <= ExpertPlus` beat nesting, zero chain overlap/recovery bugs, zero handclaps/converging hands, `>= 2.0s` crouch spacing, middle-row (`y=0/1`) post-crouch exits, floor-level (`y=0`) rare bombs (zero `face_bombs`), and `>= 60` shape variety.
   - **Multi-Song Pack Uniqueness Gate `[AV-Review]`:** Across a multi-track pack, verify: (a) `< 10%` cross-song 4-swing overlap, (b) **0 shared tracer arc segments or `>= 2b` held arcs** across songs, (c) **`>= 30 deg` HSV wall-hue separation** across songs, and (d) explicit chorus avg/peak vs. climax avg/peak arithmetic so the climax is #1 by both avg and 4-beat peak.

6. **3D Video+Audio Visual Audit + Peer Second Opinion Gate `[Playtest]` `[AV-Review]`:**
   - Render a beat-synced 3D-perspective playthrough `.mp4` with `song.egg` muxed in (apply `-af volume=-1.5dB` to prevent AAC transcode overshoot).
   - Review it directly (and/or pass to a video+audio-capable peer reviewer) specifically checking **melodic-rhythm lock**, **climax impact**, and **visual/tracer/palette distinction**.

7. **Zero-Prompt Quest 3 MTP Push, Cache Eviction & BeatSaver Packaging `[Playtest]` `[TOS]`:**
   - Package zip with `Info.dat`, `song.egg`, `cover.jpg`, and `.dat` at **zip root** (`<= 15 MiB` `[TOS]`), v3.3.0 schema (`basicEventTypesWithKeywords: {"d": []}`, `useNormalEventsAsCompatibleEvents: true`, `_fxEventsCollection: {"_fl": [], "_il": []}`).
   - Push via `scripts/push_to_quest3.ps1` to `ModData\com.beatgames.beatsaber\Mods\SongCore\CustomLevels\<Folder>\`:
     - **Evacuate existing folder via `$evacNS.MoveHere($existingDir, 16)` first** (MTP `CopyHere` hangs on overwrite!).
     - **ALWAYS evacuate `SongCore\CachedSongData.json`** during push AND **fully Quit & relaunch Beat Saber on Quest 3** (Meta button -> Quit; do not just resume from sleep) — otherwise Quest 3 serves stale cached `Info.dat` and audio!
     - Byte-size verify every copied file.

---

## 2. Non-Negotiable Choreography & Craft Laws

### Vibe-First & Anti-Template Laws `[Playtest]` `[BSMG]`
- **Every note must have a real sound behind it `[BSMG]` `[SS]`:** Map vowel onsets / drums / lead riffs — never invent filler notes.
- **Restraint builds glory `[Playtest]` `[BSMG]`:** Hold back density/power-moves in verses so the song's **ONE defining 8-15s climax** erupts into unmistakable full-body swings. Emphasis ladder: `single < 2-note slider/chain < stack < 3-note slider < window < tower`.
- **Exact triggers for signature moves `[Playtest]`:**
  - **Diagonal Windows (`window_diag`)** -> reserve for **cracking choruses & heavy bass drops** (plus select clean fast sections on Expert+ FitBeat only).
  - **4-Part Glowing Tracers (`sliders`, `mu 1.2-1.5`)** -> reserve for **full-harmony / full-chorus climax rhythms that DROP right after** (tailor geometry per song).
  - **Center-Lane Chest Mines** -> **scarcity = magic.** Use **1-2 lethal peaks** on an aggressive track; never spam across every song.
- **Chorus repetition without robotic looping `[Corpus-77]` `[Playtest]`:**
  - **NEVER place the exact same 4-beat bar twice in a row** (`longest identical run == 1`). Cycle `A -> mirror(A) -> A' -> B` using `bm.mirrored()`.
  - Identical returning choruses fully repeat their iconic choreography; only upgrade where the music itself changes.

### Biomechanics, Flow & Hard Limits `[BSMG]` `[MC]` `[BL]` `[SS]` `[Corpus-77]`
- **Forehand/backhand & hand-specific diagonals `[BLA]` `[Corpus-77]`:**
  - Right hand forehand = `DOWN (1)` + **inward `DL (6)`**; backhand = `UP (0)` + outward `UR (5)`. Left hand mirrors (`DOWN (1)` + **inward `DR (7)`**; `UP (0)` + `UL (4)`).
  - Fast swings (`< 260ms`) stay at `0 deg / 45 deg` wrist rotation (`180 deg / 135 deg` arrow diff); `90 deg` needs time (`>= 260ms` E+, `>= 300ms` Ex, `>= 400ms` Hard); `0 deg / 45 deg` arrow diff = reset (forbidden on Hard+ without bomb/long rest).
  - Track vertical wrist state across horizontal cuts (`DOWN -> HORIZ -> UP` legal; `DOWN -> HORIZ -> DOWN` forbidden).
  - Positive `)(` wrist paths > `()`; enter body leans on forehand (down), exit on backhand (up).
- **Zero Banned Patterns `[BSMG]` `[MC]`:** Zero handclaps, pre-swing blocks, hammer hits, shrado angles, staircases, triangles, face punchers, or HJD-window vision blocks (`(1,1)/(2,1)` — use outer `(0,1)/(3,1)` freely).
- **FitBeat Wall Craft & Biomechanical Lead-Ins `[Playtest]` `[FitBeat-Bench]` `[SS]` `[BL]`:**
  - **Wall Thickness:** Never leave interactive dodge/crouch walls as paper-thin `20-25ms` sheets (players graze through with almost no penalty). Give interactive side-dodge walls **`~140ms`** (`~2.5m` slab) and crouch walls **`~65ms`** (`~1.2m` slab, leading in ~45ms early so post-crouch exit recovery stays generous) — always `>= 20ms` for SS/BL compliance. Never cover both middle lanes `(x=1, x=2)` full-height; never flip left/right walls `< 0.85b` / `< 500ms`.
  - **Pre-Crouch Lead-In:** Never place an `UP` swing `< 0.65b` before a crouch wall — lead in with `DOWN/DL/DR` into the squat, then launch back up `0.5-0.75b` after.
  - **Pre-Window Coil:** Coil hands naturally right before side dodge walls & diagonal windows so there is zero awkward jolt or wrist hitch.
- **Start / End Margins `[SS]` `[BL]` `[CUR]`:** First note/bomb/dodge `>= 2.0s` (hard floor `1.5s`); outro `>= 2.0s` after last object (`< 15s`).
- **BeatSaver Publishing & AI Disclosure `[TOS]`:** Always truthfully check BeatSaver's AI/auto-generated disclosure box whenever AI or scripts generate note placements (see `references/expert_rules_and_corpus.md` §3). Note that AI-flagged maps are hidden by default in search (`Human` filter), remain fully playable via direct links & BeatSaver playlists with normal unranked leaderboards, and may be subject to BeatSaver's retention policy — always keep local `.zip` and `.bplist` archives.
