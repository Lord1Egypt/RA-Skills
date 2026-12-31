# Beat Saber Expert Mapping Rules, Ranking Criteria & 77-Map Human Corpus Reference

Deep reference companion to [`SKILL.md`](../SKILL.md). Every rule is tagged by provenance so hard ranking limits, community craft consensus, measured human statistics, and personal FitBeat taste never get conflated.

## Provenance Tags & Attribution

| Tag | Source |
|---|---|
| `[BSMG]` | BSMG Mapping Wiki (basic, intermediate, downmapping, lighting, glossary) — CC BY-NC-SA 4.0 |
| `[SS]` | ScoreSaber Mapping Criteria & Technical Limits — CC BY-NC-SA 4.0 |
| `[BL]` | BeatLeader Ranking Criteria & NQT Guidelines |
| `[CUR]` | BeastSaber Curation Guidelines |
| `[TOS]` | BeatSaver Terms of Service |
| `[MC]` | Kival Evan's `BeatSaber-MapCheck` & `BeatSaber-Deno` (MIT) |
| `[BLA]` | BeatLeader Analyzer source |
| `[Corpus-77]` | `obezeq/beat-saber-agent` (MIT) statistical parse of 77 top-rated human maps (71 curated, 48 mappers, 2021–2026) |
| `[FitBeat-Bench]` | Dissection of 11 Scarladore, 4 Bellus v3.3, Joetastic, Mr-Mad-Cow, Burning Sands & Nightwish *Amaranth* maps |
| `[Playtest]` | Live Quest 3 (`1.40.8`) headset playtest findings across iterative builds |

> **Licensing note:** Rules/stats derived from `obezeq/beat-saber-agent` and `BeatSaber-MapCheck` are MIT-licensed. Concepts paraphrased from the BSMG and ScoreSaber wikis carry CC BY-NC-SA 4.0 attribution requirements for any direct text reuse (non-commercial, share-alike).

---

## 1. Forehand/Backhand Parity, Wrist Strain & Angle-Change Flow

### Natural Axis & Wrist Strain `[BLA]` `[Corpus-77]`
Cut directions: `0=UP`, `1=DOWN`, `2=LEFT`, `3=RIGHT`, `4=UL`, `5=UR`, `6=DL`, `7=DR`, `8=DOT`.
- **Right hand natural forehand:** `247.5°` (between `DOWN` `270°` and inward `DL` `225°`).
- **Right hand natural backhand:** `67.5°` (between `UP` `90°` and outward `UR` `45°`).
- **Left hand mirrors:** forehand `292.5°` (`DOWN` + inward `DR`), backhand `112.5°` (`UP` + outward `UL`).

| Right-hand cut | `U (0)` | `D (1)` | `L (2)` | `R (3)` | `UL (4)` | `UR (5)` | `DL (6)` | `DR (7)` |
|---|---|---|---|---|---|---|---|---|
| Strain as **Forehand** | `157.5°` | **`22.5°`** | `67.5°` | `112.5°` | `112.5°` | `157.5°` | **`22.5°`** | `67.5°` |
| Strain as **Backhand** | **`22.5°`** | `157.5°` | `112.5°` | `67.5°` | `67.5°` | **`22.5°`** | `112.5°` | `157.5°` |

- `[Corpus-77]`: **82–90%** of all curated human swings sit at `strain = 22.5°`. `67.5°` adds dance flavor; `112.5°` must be rare & slow; `> 113°` forces a palm-up break / reset.
- **Hand-specific diagonals `[Corpus-77]`:** Right hand forehand cuts are `DOWN (23.3%)` and **inward `DL` (`6`, `18.1%`)** — NOT `DR` (`7`, only `5.3%`, 90% in lane 3)! Left hand mirrors (`DOWN 24.0%`, **inward `DR` (`7`, `17.6%`)**).

### Angle Change & Wrist Rotation Law `[BSMG]` `[Corpus-77]`
Let `arrow_diff = adiff(prev_dir, next_dir)` and `wrist_rotation = adiff(prev_dir + 180°, next_dir)`:

| Arrow diff | Wrist rotation | Result | Fast-pattern rule |
|---|---|---|---|
| `180°` or `135°` | `0°` or `45°` | **Flows cleanly** | Keep fast bursts (`< 260ms`) strictly here |
| `90°` | `90°` | **Needs time** | Min gap: `>= 260ms` (E+), `>= 300ms` (Ex), `>= 400ms` (Hard) |
| `45°` or `0°` | `135°` or `180°` | **Forces reset** | Avoid on Hard+ unless signalled with bomb/long rest (`>= 430–600ms`) |

### Ergonomic Comfort Rules `[BSMG]`
- **Curvature:** Positive `)(` wrist paths feel effortless; negative `()` paths tax wrists — cap negative curvature to `45°` at speed.
- **Leans:** Enter body leans on a **forehand (down)** swing and exit on a **backhand (up)** swing.
- **Spacing = Effort:** 1-cell jump = low effort; 2 cells = moderate; 3+ cells = full-arm emphasis.
- **Bomb-signalled resets:** Only after forehand, place row-0 bombs at **2/3 to 3/4** of the gap (never the midpoint!), covering only where the sabers finished.
- **Crossed doubles `[BSMG]`:** Slicing **left** puts **Red (left) on top**; slicing **right** puts **Blue (right) on top**.
- **"Beat Saber, not Beat Drummer!" `[BSMG]`:** Drums rebound; sabers pass *through* blocks.

---

## 2. The 7+ Banned Patterns (Automated in `bs_engine.py` v4)

1. **Handclaps `[BSMG]` `[MC]`:** Opposite-color notes on the same beat whose arrows point at each other (`dist <= 1` within `45°`, `<= 1.5` within `30°`, `<= 2` within `15°`) OR adjacent notes pointing away (`dist <= 1` within `>= 135°`, `<= 1.5` within `>= 160°`).
2. **Pre-Swing Blocked `[MC]` `[BL R3B]`:** Opposite-color note on the same beat within `dist <= 2` sitting in the approach line of an arrow (`not points_at(a, b, 150°)`). Example illegal look-alike: `L(2,0,DR) + R(3,1,UR)`.
3. **Hammer Hits `[BSMG]` `[MC]`:** Bomb within `-125ms..+75ms` and `dist <= 2` of a note where the arrow points straight into (`<= 15°`) or straight out of (`>= 165°`) the bomb.
4. **Vision Blocks `[BSMG]` `[MC]` `[BL R5A/R8D]`:** Notes in center-middle `(1,1)` or `(2,1)` hide that half of the grid (`lanes 0–1` or `2–3`) until `min(VB_MS[diff], HJD_ms)` passes (`500ms` E+, `625ms` Ex, `750ms` Hard). Also during a crouch wall and `0.5b` after, `(1,0)` and `(2,0)` act as VBs `[BL R8D]`.
5. **Shrado Angles `[BSMG]` `[MC]`:** Outward down-diagonal in a far lane (`L(0, y, DL)` or `R(3, y, DR)`) followed `< 350ms` later by an `UP` cut of the same color in a closer lane (`x=1/2`).
6. **Staircases `[BSMG]` `[MC]`:** Note `a` pointing into opposite-color follow-up `b` (`dist <= 1.5`, `points_at <= 30°`, `dt < 150ms`), causing accidental follow-through bad cuts.
7. **Triangles `[BSMG]`:** 3+ consecutive same-hand swings rotating monotonically in one direction without unwinding, forcing a hidden wrist twist/reset.
8. **Danger Dashes & Face Punchers `[BSMG]` `[CUR]`:** Walls forcing the player to the extreme playspace edge or covering both middle lanes `(x=1, x=2)` full-height; diagonal-up notes crossed into the far top corners.

---

## 3. ScoreSaber vs. BeatLeader vs. BeatSaver Publishing Rules

Keep ScoreSaber and BeatLeader criteria cleanly separated — they disagree on several items!

| Rule | ScoreSaber `[SS]` | BeatLeader `[BL]` | Our Pack Target |
|---|---|---|---|
| **Beatmap format** | v2/v3 only (**v4 barred**) | v2/v3/v4 | **v3.3.0** (`Info.dat` v2.1.0) |
| **First object** | `>= 1.5 s` | `>= 1.5 s` (`2.0 s` rec.) | **`>= 2.0 s`** (`[CUR]` bars `< 1.33s`) |
| **Outro after last object** | `> 2.0 s` and `< 15 s` | `>= 2.0 s` | **`2.5–8.0 s`** |
| **Shortest interactive wall** | `>= 15 ms` | `>= 13.8 ms` | **`>= 20 ms`** (`max(0.05b, 0.020*bpm/60)`) |
| **Same-cell spacing** | Bombs `>= 20 ms` | Objects `>= 0.5 m` | **`>= 0.5 m`** (`dt_s * NJS >= 0.5`) |
| **Same-swing angle spread** | `<= 45°` | `<= 45°` | **`<= 45°`** |
| **Chains (`burstSliders`)** | **Banned** | Allowed (with limits) | Used in FitBeat/BL builds; omit if targeting SS |
| **Arcs (`sliders`)** | Max 5 active/hand; `mu 0.1–1.5` | Allowed | Max 2–4 active/hand; `mu 1.0–1.5` |
| **Mid-song NJS changes** | Not allowed | Allowed (with limits) | Constant NJS per difficulty |
| **Difficulty spread** | Swings/s falls `10–40%` per step | Reasonable progression | `Hard (~62–68%) -> Expert (~80–85%) -> E+ (100%)` |
| **Lighting** | Sufficient throughout | `>= 1.0` event/beat avg; no strobes | `3–6` events/beat avg; zero strobes (`>= 1/4b` toggle) |

### BeatSaver TOS & BeastSaber Curation Disclosure `[TOS]` `[CUR]`
- **Mandatory AI disclosure `[TOS]`:** BeatSaver TOS requires truthfully declaring when automated note-generation tools were used (only automatic lighting is exempt). Passing generated maps off as purely human-made gets them removed + account warning; declared AI-generated maps may be pruned after 90 days at BeatSaver's discretion.
- **BeastSaber curation `[CUR]`:** Excludes auto-mapped tracks even after human edits, and bars maps starting `< 1.33 s`.
- **Upload hygiene `[TOS]`:** Zip `<= 15 MiB`, finished maps only (no WIP test uploads).

---

## 4. 77-Map Human Corpus Benchmarks `[Corpus-77]` vs. FitBeat Targets `[FitBeat-Bench]`

| Metric | Hard (`[Corpus-77]`) | Expert (`[Corpus-77]`) | Expert+ (`[Corpus-77]`) | Our FitBeat Expert+ (`[FitBeat-Bench]`) |
|---|---|---|---|---|
| **NPS overall** | `3.15` (`2.50–3.79`) | `3.89` (`3.16–4.91`) | `4.68` (`3.97–5.91`) | **`5.0–6.0`** (wide contrast!) |
| **Peak NPS (4s / 8s)** | `4.75 / 4.38` | `6.25 / 5.50` | `7.50 / 6.75` | **`7.5–8.8`** climax peaks |
| **NJS / Target RT** | `14 / 800ms` | `16 / 686ms` | `18 / 600ms` | **`18.0–18.5 / 550–610ms`** |
| **Fastest same-hand gap** | `>= 280ms` (`225` floor) | `>= 230ms` (`210` floor) | `>= 200ms` (`155` floor) | `>= 180ms` (`155` hard floor) |
| **Double events %** | `12.8%` | `15.3%` | `21.8%` | `18–28%` (saved for hits!) |
| **Diagonals %** | `26%` | `35%` | `44%` | `42–55%` (FitBeat circular flow!) |
| **Multi-note (stacks/windows)** | `1.0%` | `2.1%` | `3.8%` | `3–6%` (saved for drops/climaxes!) |
| **Longest identical 4b bar run** | **`1`** | **`1`** | **`1`** | **`1`** (NEVER same 4b bar twice in a row!) |

### Key Structural Lessons `[Corpus-77]` `[BSMG]`
- **Emphasis ladder `[BSMG]`:** `single < 2-note slider/chain < stack < 3-note slider < window < tower`. Save the top rungs so they feel massive!
- **Freeek's representation habits:** Drums = up/down, bass = bottom row, vocals = higher rows, piano/melody = pitch-following flow.
- **Choruses win via EMPHASIS, not raw speed spam `[Corpus-77]`:** In curated human maps, chorus/verse NPS ratio is only `1.01–1.02`, while **doubles, top-row height, diagonals, swing width, and lighting (`1.3x`)** surge.
- **Never repeat the exact same 4-beat bar consecutively `[Corpus-77]`:** Cycle `A -> mirror(A) -> A' -> B` (exact bar repeat share ~18–30%, copy-or-mirror ~38–53%, rhythm reuse ~83–86%).
- **Downmapping `Hard` & `Expert` `[Corpus-77]` `[BSMG]`:** Lower difficulties are **rhythmic subsets** (97–99% of hit times exist in the tier above — never invent new rhythms downstairs!). Drop off-beat `1/4` notes, keep accents/hooks/4-part glowing tracers/key FitBeat moves, and re-author poses so parity flows cleanly.
- **Exact HJD Offset Math `[MC]`:**
  ```python
  def offset_for_rt(bpm, njs, rt_ms):
      hjd = 4.0
      while njs * (60.0 / bpm) * hjd > 17.999:
          hjd /= 2.0
      return round((rt_ms / 1000.0) * bpm / 60.0 - hjd, 3)
  ```
  Always compute offset per song & difficulty — never copy offsets across different BPMs!

---

## 5. Human-Verified Idioms, Lyric Choreography & Hand-Made Lighting

### Iconic Human Flow Idioms `[Corpus-77]`
- **Croissant Stream (`X1`/`P2`):** `L(2,0,DR) -> R(1,0,DL) -> L(0,1,UL) -> R(3,1,UR)` — hands cross low, open high (`1/2` or `1/4`).
- **Single-Single-V-Double (`H3`):** `L(1,0,D) -> R(2,0,D) -> Double V: L(0,1,UL) + R(3,1,UR)` — #1 human phrase for *"and-a-ONE"*.
- **Lean Scissor (`X4b`):** `L(0,1,UL) + R(2,0,DL)` -> `L(1,0,DR) + R(3,1,UR)` — full-body chorus sway with zero vision blocks.
- **Row Climb (`X7`):** For rising pitch, keep parity intact and lift only the landing row of up-swings (`y=1 -> y=2`).

### Lyric & Narrative Choreography `[obezeq/beat-saber-agent]`
1. Write a **3–5 sentence story & emotional arc** for the song before placing a single block.
2. Give the **signature hook line** one unique physical gesture used *only* for that hook, identical every return.
3. Map **vowel onsets of stressed syllables** (snapped to `1/2`, `1/4`, or `1/3` — not consonant noise!), miming real imagery (`open`, `together`, `apart`, `slam`, `fly`, `shrug`, `sway`, `reach`, `weave`).
4. Sustained vowels `>= 0.45s` earn held **Arc trails** (`sliders`).

### Hand-Made Vanilla Lighting Craft `[BSMG]` `[Corpus-77]`
- **Assign lanes to instruments:** center (`et=4`) = kick/bass, ring lights (`et=1`) = snare/claps, side lasers (`et=2/3`) = vocals/lead (alternate left & right on syllables!), back lasers (`et=0`) = pads/chords.
- **One dominant color per section** (`~68%` dominance), swapping primary↔secondary on the chorus.
- **Pre-drop blackout (`0.5–1.0b` off)** -> **1/16-beat back-to-front drop stagger** (`center -> back -> side lasers -> rings + spin/zoom`).
- **Deliberate OFF events (`~25–30%`)** at `1/8`, `1/4`, or `1/2` beat after on — never halfway between regular hits (looks like a strobe!).
- **Laser speed (`et=12/13`):** median `2`, peak `5–7`; repeating the same speed on accents re-randomizes laser angle cleanly.
- **No strobes:** never toggle any light lane faster than `1/4` beat (`>= 1` event/beat avg; target `3–6` events/beat; fade out cleanly on outro).

---

## 6. v5/v6 Engineering & Tier-Polish Standards (`bs_linter_v5.py` + `bs_tier_polish.py`)

Hard-won engineering upgrades validated across a full 7-track (21-level) Quest 3 FitBeat EP:

### Audio Timing & Dropout-Free Linear Normalization
- **Never trust an unverified trim:** Run `bs_linter_v5.beat_phase()` across all 3 thirds of `song.egg` (`offset <= 12ms`, `drift <= 15ms`) AND verify `note_support >= 1.5x` (target `2.3-3.4x`). Confirm downbeat by ear.
- **NEVER use dynamic `ffmpeg loudnorm`:** Dynamic loudness normalization can introduce sudden `-10 to -24 dB` silent dropout pockets on dense mastered pop/EDM/Bollywood tracks. Always normalize from lossless `.flac`/`.wav` using **pure linear peak gain** (2-step encode so the decoded stereo Vorbis true peak lands at `-0.8 to -1.2 dBFS`, strictly `< -0.5 dBFS`, with `max_dip > -1.0 dB` vs lossless source).
- **Quest 3 Environment & Cache Safety:** Stick to v2-lit forward-facing environments (`BigMirror`, `Dragons`, `Kaleidoscope`, `Origins`, `Timbaland`, `Triangle`, `Nice`) when using v2 `basicBeatmapEvents` — v3-GLS environments (`Weave`, `Pyro`, `TheSecond`, `EDM`) render pitch black without v3 color-box lighting. Always clear `SongCore\CachedSongData.json` on MTP push and fully Quit & relaunch Beat Saber on Quest 3.

### Linter v5 Global Parity, Variety & Geometry Standards
- **Viterbi global parity solver:** Finds the minimum-strain forehand/backhand path across the entire map instead of greedy one-swing guessing (cuts false positives on 12 human benchmarks from `1,020` -> `42`, and cleanly legalizes `45 deg`-rotation horizontal cuts like `R: DL -> RIGHT` & `UR -> LEFT`).
- **Strict beat grid:** Only exact fractions (`1/4`, `1/6`, `1/8`, `1/16`) allowed unless explicitly whitelisted in `grid_exceptions`. Never nudge timestamps to dodge a millisecond gate.
- **Variety floors (`ExpertPlus`):** `distinct_shapes >= 60`, `unique_4swing_pct >= 50%`, `straight_down_pct <= 30%`, `horizontal_pct >= 3%` (target `8-15%`).
- **Cross-difficulty spread (`lint_set`) & Tier Polishing (`bs_tier_polish.py`):**
  - Swings/s falls `10-40%` per tier (`[SS]`), with `100%` beat-time nesting (`Hard <= Expert <= ExpertPlus`).
  - **Expert Climax Smoothing:** Uncross non-dodge cross-lane notes back to home lanes (`L in {0,1}`, `R in {2,3}`) and soften fast horizontal/cross-body angles while keeping Expert speed, ribbons, chains, and full FitBeat walls intact.
  - **Hard Chorus Gap-Filling:** Fill active Hard-only gaps `>= 1.35s` using parity-preserving pairs strictly at existing Expert timestamps (`100%` nesting, `>= 250ms` per-hand spacing).
  - **Human Diagonal Progression Ladder:** Straighten routine diagonals on Hard (`~26%`) and Expert (`~40%`) while preserving diagonals on arcs, chains, windows, and peak accents — keeping `ExpertPlus` untouched.
- **Crouch, Bomb, Chain & Wall Hygiene:**
  - Give interactive side-dodge walls **`~140ms`** (`~2.5m` slab) and crouch walls **`~65ms`** (`~1.2m` slab, leading in ~45ms early) so players have real incentive to lean/duck while keeping post-crouch exits clean.
  - Include 2-wide corner crouches (`quarter_open_*`) in crouch lead-in/exit checks; keep post-crouch exits on `y=0/1` (no top-row `y=2` `< 300ms` after crouch) and space crouches `>= 2.0s` apart.
  - Rare center bombs go on floor `y=0` (avoid `y=1` `face_bombs` vision blocks).
  - Never stack a bottom block on the same cell as a downward Chain's tail (`chain_overlap`), and always leave `>= chain_dur` same-hand recovery (`chain_recovery`).
  - Avoid converging double follow-throughs (`hands_converge`) — use 2-lane-separated **Parallel Diagonal Windows** instead.
  - Always give walls a **distinct contrasting hue far from BOTH sabers** (minimum `>= 30 deg` HSV separation across multi-track packs).
