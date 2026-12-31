# Low-RAM Linux Survival Checklist (1–2 GB Hosts)

Practical guidance for keeping a 2 GB ARM64 box or micro VPS responsive 24/7 while running multiple AI coding CLIs.

## 1. Memory & Swap Hygiene
- **Check `MemAvailable`**, not `free`: Linux uses spare RAM for disk cache; `agentbox status` reports true `MemAvailable`.
- **Prefer `zram` on SD/eMMC boards**: On Raspberry Pi or ARM TV boxes, compressed in-RAM swap (`zram-tools` / `systemd-zram-generator`) avoids wearing out flash storage and absorbs transient Node/Python spikes. Ask the user before installing or enabling `zram`.
- **Keep idle RAM under ~500 MB**: Avoid running persistent Docker daemons, Electron apps, or always-on Jupyter/VNC servers when idle. Start them on demand and stop them after use.

## 2. Lightweight Tool Substitutions
When installing helper tools for your agents on a small box:

| Heavy Default | Lightweight Drop-In | Typical RAM Saved |
| :--- | :--- | :--- |
| Full TeX Live / XeLaTeX | `typst` | Hundreds of MB; compiles in < 1 s |
| Headless Chromium / Playwright | `curl` -> `lightpanda` (~30 MB) -> Chromium only for visuals | 500–700 MB per idle tab |
| `pip` / `conda` | `uv` (single static binary) | Faster installs, much lower peak RSS |
| Local GPU / video transcoding | Remote GPU host + `waitfor` watcher | Keeps box cool and responsive |

## 3. Concurrency Rules for Multi-Agent Windows
1. **Prefix spikes with `heavy`**: Never run two builds, headless browsers, LibreOffice conversions, or `ffmpeg` encodes at the same time on 2 GB RAM.
2. **Always close browsers**: If Playwright/Chromium is used for a screenshot or login flow, close it immediately once finished.
3. **Preserve prompt caches**: Let `agentbox sync` copy shared instructions and memory only when bytes actually change so mtimes remain stable across agent windows.
4. **Separate `oom_score_adj`**: Keep secondary or standby agent profiles at `800`–`900` in `~/.agentbox/config.toml` so the kernel reclaims idle helpers first if memory tightens.
