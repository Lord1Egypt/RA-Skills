---
name: sfxmint-ui-sounds
description: "Add crisp, restrained CC0 1.0 UI micro-interaction sound effects to web, Electron, and Tauri apps using SFXMint roles, ui-crisp/ui-soft sets, and zero-dependency Web Audio."
metadata:
  ohmygame-title: SFXMint UI Micro-Sounds
  ohmygame-title-zh-CN: SFXMint 应用 UI 微交互音效
  ohmygame-description-zh-CN: 为 Web 与桌面应用挑选克制干脆的 CC0 UI 音效（按钮、保存、通知、报错），附零依赖播放、首次手势解锁与静音持久化规范。
  ohmygame-categories: assets feel
---

# SFXMint UI Micro-Sounds

Add tactile, restrained interface feedback to web apps, dashboards, and desktop tools using CC0 1.0 cues from [SFXMint](https://sfxmint.com).

## Pick the right cues (keyless discovery)

- **Whole app UI kit**: inspect `GET https://sfxmint.com/api/v1/sets/ui-crisp?via=skill` (dry, bright, for developer tools & dashboards) or `GET https://sfxmint.com/api/v1/sets/ui-soft?via=skill` (warm, gentle, for consumer & chat apps).
- **Single interaction role**: `GET https://sfxmint.com/api/v1/roles?via=skill` (`button-click`, `purchase-success`, `error`, `notification`, `toggle`).
- **Custom search**: `GET https://sfxmint.com/api/v1/search?q=soft+click&max_duration_ms=300&response=structured&via=skill`.
- **Remote MCP / CLI**: `https://sfxmint.com/mcp` or `npx sfxmint add --set ui-crisp`.

## UI audio quality bar

- **Short and crisp**: prefer `acoustics.onset_ms < 50`, `peak_ms < 120`, and audible duration `<= 300 ms`.
- **Restrained volume**: default master volume `<= 0.5`, UI cues `0.3–0.45`, success/alert accents `0.5–0.65`.
- **Zero annoyance**: one sound per meaningful action; never trigger on every keystroke; disable hover cues on touch devices (`matchMedia('(hover: hover)')`).
- **Autoplay & mute**: unlock audio only on user gesture (`audio.play().catch(() => {})`), preload the top 3–5 cues, and ship a persisted mute toggle in `localStorage`.
- **Zero-dependency browser use**: permanent CC0 URLs (`/dl/<slug>.mp3`) support CORS `*` and immutable caching; bundle local `?trim=1` WAV/MP3 files for offline/Electron/Tauri builds (API downloads use a free-to-start key from `https://sfxmint.com/dashboard/keys`).
