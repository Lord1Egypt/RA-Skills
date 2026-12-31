# Beat Saber FitBeat & Dance-Tech Mapper Skill (`beatsaber-fitbeat-mapper`)

An open-source AI agent skill and Python toolkit for building **Beat Saber v3.3.0** Hard, Expert FitBeat, and Expert+ FitBeat maps for **Quest 3 standalone (`1.40.8`)**, PCVR, and BeatSaver.

## Contributors

- **Senrab ([@NimbleOxen](https://github.com/NimbleOxen))** - song curation, live Quest 3 playtesting, FitBeat choreography & vibe direction
- **Roxy (Gemini Neon)** - end-to-end choreography authoring, `bs_engine.py`, `bs_tier_polish.py`, audio pipeline, lighting, Quest 3 MTP tooling & `SKILL.md` playbook
- **Claude** - `bs_linter_v5.py` Viterbi global parity & audio beat-phase linter, mapping literature synthesis & structural review

---

## Side-by-Side Comparison: Auto-Gen vs. Baseline Agent vs. Skill-Guided Master

![Nadiyon Paar Climax: Beat Sage v2 vs Neon Baseline (Early V1) vs Neon + Skill (Final Master)](demo/nadiyon_paar_climax_3way_comparison.gif)

*[Download full silent HD 3-way comparison clip (`demo/nadiyon_paar_climax_3way_comparison.mp4`)](demo/nadiyon_paar_climax_3way_comparison.mp4)*

One-click auto-generators like Beat Sage did something awesome for the Beat Saber community: they made it possible to drop in almost any song and get a playable chart in seconds, with surprisingly solid neural beat detection. Naturally, though, a single-pass audio-to-blocks model runs into real structural limits: it often falls back to a fixed BPM grid (drifting off the true tempo), relies heavily on bottom-row blocks and dot notes, doesn't preserve repeating chorus motifs or build toward a song's big climax, and can't coordinate v3 arcs, stage lighting, or FitBeat dodge walls with human wrist flow.

On the other hand, asking a general-purpose coding agent to write a map from scratch without domain craft (our own **Early V1 Baseline**) has a different failure mode: it produces v3 arcs, walls, and lighting, but falls into rigid beat-grid loops, awkward parity resets, subtle audio offset drift, and bomb clutter.

This skill bridges that gap. Your AI coding agent **listens directly to the track, designs bespoke choreography per musical section, lints every swing against real biomechanical and audio-sync rules, and iterates from your actual headset feedback.**

Here is a real apples-to-apples benchmark on the exact same audio track (*Nadiyon Paar*, Expert+) run through the same automated linter (`scripts/bs_linter_v5.py`):

| Metric (`Nadiyon Paar`, Expert+) | Beat Sage v2 (One-Click) | Neon Baseline (Early V1) | Neon + Skill (Final Master) |
|---|---:|---:|---:|
| **Mapped BPM vs. True `125.0`** | `120.0` (grid drifts across song) | `125.0` | **`125.0`** |
| **Audio Beat-Phase Lock (thirds)** | `0 / +89 / +47 ms` (`sharpness 1.3`) | `-52 / -53 / -52 ms` (late) | **`+2 / +2 / +2 ms` (`sharpness 7.6`)** |
| **Audio Onset Support** | `3.38x` (strong transient hits) | `1.13x` (rigid grid, weak lock) | **`2.83x`** (locked to real musical hits) |
| **Linter v5 Hard Errors** | `583` (`472` off-grid, `69` angle flow, `23` parity, `10` vision blocks) | `242` (`99` parity, `94` off-grid, `30` handclaps, `16` hammer hits) | **`0`** |
| **Dot Blocks (non-directional)** | `175` (`27.1%`) | `0` (`0%`) | **`0` (`0%`)** |
| **Vertical Row Spread (Bot / Mid / Top)** | `73% / 14% / 12%` (bottom-heavy) | `47% / 13% / 40%` | **`49% / 19% / 31%`** (balanced sweep) |
| **Unique 4-Swing Variety** | `97%` (no repeating chorus hooks) | `29%` (robotic looping) | **`74%`** (human motif + variation sweet spot) |
| **v3 Arcs / Lighting Events** | `0` arcs / `0` lights | `38` arcs / `2,111` lights | **`40` arcs / `1,922` lights** |
| **Bombs (Total / Center)** | `79` (`38` center) | `66` (`66` center) | **`0`** spam |
| **Climax Window (`80.5s-100.0s`)** | `85` notes (`23` dots), `0` arcs, `3` walls (`4.36 NPS`) | `105` notes, `12` arcs, `14` walls (`5.38 NPS`) | **`123` notes, `22` soaring arcs, `40` FitBeat walls (`6.31 NPS`)** |
| **Cross-Tier Beat Nesting** | Single difficulty only | `53%` Hard-in-Ex / `40%` Ex-in-E+ | **`100%` Hard <= Expert <= Expert+** |

*How to read the error row: the final map was revised until this linter reported 0 errors, and the other two were not. So that row shows that the skill meets its own rules, not that a neutral judge scored the maps. The best test is to play them.*

---

## How This Skill Was Built (And Why It Works in Practice)

This wasn't written as theory. Every rule and script in this repo was forged while building, debugging, and live-playtesting a full **7-track (21-level) [Bollywood Fusion / Hindi FitBeat EP](https://beatsaver.com/playlists/1337162)** on Quest 3 standalone:

1. **Direct learning from real maps:** We dissected top community FitBeat and dance-tech maps (Scarladore FitBeats, Bellus v3.3, *Burning Sands*, *Livin' La Vida Loca*, *The Rebel Path*, *Amaranth*) alongside statistical benchmarks from the 77-map curated human corpus to learn how great mappers build flow, restraint, chorus mirroring, and iconic climax power moves.
2. **Indirect learning from mapping literature:** We distilled the BSMG mapping wiki, ScoreSaber/BeatLeader criteria, and `MapCheck` banned-pattern rules into a strict automated linter (`scripts/bs_linter_v5.py`) with a Viterbi global parity solver and audio onset verification.
3. **Listening directly to the music:** Early passes that leaned on RMS energy curves missed the real soul of songs (like an a-cappella clap-along or a single 10-second vocal climax). Having the agent listen directly to the track end-to-end let us map actual vocal phrasing, lyric gestures, and drop transitions.
4. **Multiple rounds of live Quest 3 playtesting:** Every awkward wrist hitch, flat climax, over-complex Expert crossover, empty Hard chorus gap, and paper-thin dodge wall discovered inside the headset was turned into either a permanent mapping rule or an automated pass (`scripts/bs_tier_polish.py`).
5. **Real hardware troubleshooting baked in:** Half of making great Quest 3 maps is avoiding obscure engine traps. This skill encodes the hard-won fixes we hit along the way:
   - **Silent/crashing audio on Quest 3:** Embedded album art muxes a video stream at index `0` and breaks Unity's Ogg loader (fixed with strict `-vn -map 0:a:0` encoding).
   - **Random 2-second volume dropouts:** Dynamic `ffmpeg loudnorm` carved `-10` to `-24 dB` silent pockets into dense mastered tracks (fixed by switching to pure 2-step linear peak normalization from lossless `.flac`/`.wav`).
   - **Pitch-black backgrounds:** Beat Saber v3 GLS environments (`Weave`, `Pyro`, `TheSecond`, `EDM`) render completely black under v2 `basicBeatmapEvents` (solved with a verified list of glowing v2 forward-facing stages).
   - **Stale Quest 3 song cache:** Pushing updated maps over USB MTP fails silently if `SongCore\CachedSongData.json` isn't cleared (automated inside `scripts/push_to_quest3.ps1`).
   - **Inverted difficulty ladders:** Naive downmapping often leaves Hard *more* diagonal than Expert+ and leaves awkward multi-second dead gaps during choruses (automated inside `scripts/bs_tier_polish.py` without touching your approved Expert+ chart).

---

## Who This Is For

- **VR players & fitness enthusiasts** who want playable, musical FitBeat maps for favorite songs that nobody has mapped yet, without spending 20 hours placing blocks by hand.
- **Mappers & tinkerers** who want an automated Viterbi parity/audio-phase linter, a Hard/Expert tier polisher, and a zero-prompt Quest 3 MTP pusher in one place.
- **AI agent builders** looking for a concrete example of turning iterative human feedback and domain literature into a genuinely useful `SKILL.md` workflow.

---

## What's Included

```text
beatsaber-fitbeat-mapper/
├── LICENSE                               # MIT
├── SKILL.md                              # End-to-end mapping playbook & craft laws
├── references/
│   └── expert_rules_and_corpus.md        # BSMG, ScoreSaber, BeatLeader & 77-map human corpus reference
├── scripts/
│   ├── bs_engine.py                      # Beat Saber v3.3.0 map builder (FitBeat walls, ribbons, chains, lighting, mirroring)
│   ├── bs_linter_v5.py                   # Viterbi global parity solver, strict grid, audio beat-phase & onset audit
│   ├── test_bs_linter_v5.py              # Tests for the linter: plants each hazard in a clean map and checks it is caught
│   ├── bs_tier_polish.py                 # Post-build Hard/Expert polisher (climax smoothing, gap-filling, diagonal ladder)
│   └── push_to_quest3.ps1                # Zero-prompt Windows MTP Quest 3 pusher + SongCore cache eviction
├── artwork/
│   └── sabrewalle_ep_cover.jpg
└── demo/
    ├── nadiyon_paar_climax_3way_comparison.gif
    └── nadiyon_paar_climax_3way_comparison.mp4
```

---

## How to Install

Install via [skills.sh](https://skills.sh) (works with Claude Code, Antigravity, Cursor, Codex, and other `SKILL.md`-compatible agents):

```bash
npx skills add NimbleOxen/beatsaber-fitbeat-mapper
```

Or clone/copy this folder into your agent's skills directory:

- **Antigravity / Gemini CLI:** `~/.gemini/config/skills/beatsaber-fitbeat-mapper/`
- **Claude Code:** `~/.claude/skills/beatsaber-fitbeat-mapper/`
- **Cursor / Codex / OpenClaw:** your workspace or global `skills/beatsaber-fitbeat-mapper/` folder

### Python Dependencies (for `scripts/`)
```bash
pip install numpy scipy
```
*(Requires `ffmpeg` and `ffprobe` on `PATH` for audio alignment and `.egg` encoding.)*

---

### Run the Linter Tests
```bash
python scripts/test_bs_linter_v5.py
```
*(The human-map test is skipped unless you add your own `scripts/benchmarks/` folder of maps. The audio tests need `ffmpeg`.)*

### Quest 3 Pusher Backups
`push_to_quest3.ps1` checks your local song folders before it touches the headset. If a file cannot be verified, or if you used `-PrunePrefixes`, it keeps the old Quest folders in `scripts/_quest_evac_<date>/` and prints the path.

---

## Example Output: Play the EP Built With This Skill

<table>
  <tr>
    <td width="160" valign="middle">
      <a href="https://beatsaver.com/playlists/1337162"><img src="artwork/sabrewalle_ep_cover.jpg" width="144" alt="Sabrewalle - Bollywood Fusion / Hindi FitBeat EP cover"></a>
    </td>
    <td valign="middle">
      <strong><a href="https://beatsaver.com/playlists/1337162">Sabrewalle - Bollywood Fusion / Hindi FitBeat EP on BeatSaver</a></strong><br>
      7 songs, 21 levels (Hard, Expert FitBeat, Expert+ FitBeat) built end-to-end and Quest 3 playtested with this skill.
    </td>
  </tr>
</table>

---

## BeatSaver AI Disclosure Reminder

Per BeatSaver's Terms of Service, always truthfully check the **AI / Auto-generated** disclosure box whenever AI or automated scripts place notes. AI-flagged maps still get normal unranked leaderboards and work cleanly through direct links and BeatSaver playlists.

## License & Attribution

- Original code and scripts in `scripts/` are licensed under the **MIT License** (see [`LICENSE`](LICENSE)).
- Mapping criteria summaries in [`references/expert_rules_and_corpus.md`](references/expert_rules_and_corpus.md) attribute concepts from the BSMG Mapping Wiki and ScoreSaber Criteria (**CC BY-NC-SA 4.0**), `BeatSaber-MapCheck` (MIT), and `obezeq/beat-saber-agent` (MIT).
