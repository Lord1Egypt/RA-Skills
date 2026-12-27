---
name: sfxmint-game-audio
description: "Add real CC0 1.0 game sound effects, 532 seamless looping BGM tracks, 38 curated game sound sets, and optional AI SFX/music/character voices via SFXMint instead of raw oscillator beeps."
metadata:
  ohmygame-title: SFXMint Game Audio
  ohmygame-title-zh-CN: SFXMint 游戏音效与无缝 BGM
  ohmygame-description-zh-CN: 用 SFXMint 免费 CC0 音效库、532 首无缝循环 BGM 与 38 套游戏包替代蜂鸣合成，附四级游戏混音与按需 AI 现做工作流。
  ohmygame-categories: assets feel
---

# SFXMint Game Audio

Replace raw oscillator beeps with real CC0 1.0 sound effects, verified seamless looping BGM, and curated game sound sets from [SFXMint](https://sfxmint.com).

## Live access (pick what is available)

1. **OhMyGame plugin**: install `sfxmint/sfxmint` and use `sfxmint_search`, `sfxmint_music`, `sfxmint_sets`, `sfxmint_add`, `sfxmint_add_set`, `sfxmint_sound`, `sfxmint_compose`, `sfxmint_speak`.
2. **Remote MCP**: connect `https://sfxmint.com/mcp` (keyless discovery & auditioning).
3. **Thin CLI**: `npx sfxmint tools`, `npx sfxmint call <tool> '<json>'`, or `npx sfxmint add coin jump hit`.
4. **Plain HTTP** (keyless search):
   - SFX: `GET https://sfxmint.com/api/v1/search?q=coin+pickup&response=structured&via=skill`
   - BGM: `GET https://sfxmint.com/api/v1/music?collection=8-bit-chiptune&loop_only=true&via=skill`
   - Sets: `GET https://sfxmint.com/api/v1/sets?via=skill` and `GET https://sfxmint.com/api/v1/sets/platformer?via=skill`

Never invent slugs, set IDs, or download URLs; always use URLs returned live.

## Workflow rules

1. **Free CC0 library first**:
   - Whole game bootstrap: inspect `sets` (`platformer`, `rpg`, `fps-shooter`, `cozy`, `ui-crisp`) before searching cues one by one.
   - Individual SFX: search by what the sound *is* (`"sword slash"`, `"wooden door creak"`), not the scene around it.
   - BGM: filter with `loop_only=true` and prefer `loop_wav_url` (`/dl/music/loop/<slug>.wav`) for gapless loops.
   - Tight hits: prefer silence-trimmed `?trim=1` WAV (`/dl/<slug>.wav?trim=1`) to eliminate leading silence and MP3 encoder framing delay.
2. **Scale auditioning**: for 1–3 events, pick one best cue per event; for 4+ events, create one zero-credit `/listen` page (`create_listen_page` / `POST /api/v1/listen`) with ~3 candidates per event so the user can approve before downloading.
3. **Ask before paid AI generation**: when bespoke SFX, custom themes, or character dialogue are needed, ask the user before calling keyed generation endpoints (`POST /api/v1/orders` / `generate_sound` / `generate_music` / `generate_voice`). Reuse the first line's `order_id` as `reference_order_id` to lock a character's voice across lines. Relay any `pay_url`, `buy_url`, or `sfxmint.com/dashboard/keys` link verbatim.
4. **Provenance**: keep downloaded originals, `page_url`, license (`CC0-1.0` for library, commercial license for AI takes), and SHA-256 hashes in `SOUNDS.md`.

## Game audio wiring checklist

- **Unlock on first user gesture**: never play on mount; resume `AudioContext` on first click/tap/keypress and guard `audio.play().catch(() => {})`.
- **Four-tier mix**: BGM `0.25–0.35`, ambience `0.20–0.30`, UI/footsteps `0.35–0.50`, impacts/pickups/voice `0.70–0.90`.
- **Prevent rapid-fire fatigue**: enforce `>= 50 ms` cooldown per cue on footsteps, coin streams, and gunfire; vary `playbackRate` (`0.94–1.06`) or rotate 2–3 variants.
- **Mute toggle**: persist mute state in `localStorage`.
