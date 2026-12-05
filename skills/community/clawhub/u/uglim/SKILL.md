---

name: uglim

description: Use when you need to perceive, inspect, or operate a Linux X11 graphical desktop or browser UI using pure-vision screen parsing and mouse/keyboard automation via the uGlim HTTP sidecar.

homepage: https://github.com/braveheart2048/uGlim

metadata:

  openclaw:

    requires:

      bins: ["python3", "xdotool", "scrot", "xprop"]

---



# uGlim — Pure-Vision Desktop & Browser Control



## 0. First-Time Setup (Sidecar Bootstrap)

`{baseDir}/scripts/uglim-act` is bundled with this skill, while the local perception sidecar (`uGlim` HTTP server + OCR/UI weights) is installed on demand from GitHub.



Before running `glimpse`, check whether the sidecar is already reachable:

`curl -sf "${UGLIM_URL:-http://127.0.0.1:8502}/health"`



If unreachable, bootstrap it once:

1. Clone the sidecar repository if `~/.local/share/uglim` does not exist:

   `git clone https://github.com/braveheart2048/uGlim.git ~/.local/share/uglim`

2. Install Python dependencies and initialize local OCR/detection weights:

   `cd ~/.local/share/uglim && uv sync`

3. Check `.env` (copy from `.env.example` if missing). If VLM API credentials are not configured yet, ask the human to provide them (or run with `--no-vlm` for OCR-only mode).

4. Start the sidecar using `./scripts/up.sh` (default port `8502`). If port `8502` is already occupied, start on another free port (e.g., `8503`) and pass `UGLIM_URL=http://127.0.0.1:8503` when invoking `{baseDir}/scripts/uglim-act`.



## 1. Core Rules

1. **Never send raw screenshots to a multimodal model**: Always call `{baseDir}/scripts/uglim-act glimpse` and reason solely from the returned `layout_yaml` and element refs (`e1..eN`).

2. **Batch `--wait` + `--glimpse` combos**: Chain `--wait <sec> --glimpse` on `click`, `type`, `key`, `scroll`, or `drag` to avoid wasted extra turns when waiting for page loads or popups.

3. **Never guess coordinates**: Click/type/hover using observed `[eN]` refs (or exact `x,y` when targeting empty canvas areas).



## 2. `{baseDir}/scripts/uglim-act` Cheat Sheet

Environment overrides: `UGLIM_URL` (default `http://127.0.0.1:8502`), `DISPLAY` (inherits current X11 display, e.g., `:0` or `:1`), `UGLIM_STATE_FILE` (`/tmp/uglim_last.json`).



### Perceive

- `{baseDir}/scripts/uglim-act glimpse [--scope <app>] [--no-vlm]` — Capture screen (`scrot`), auto-detect active window `WM_CLASS` as `app_scope`, upload to `/parse`, and print `frame_id`, `active_app`, and `layout_yaml`.



### Mouse & Pointer

- `{baseDir}/scripts/uglim-act click <eN|x,y> [--wait 1.5] [--glimpse]` — Left-click.

- `{baseDir}/scripts/uglim-act dblclick <eN|x,y> [--wait 1.0] [--glimpse]` — Double-click.

- `{baseDir}/scripts/uglim-act rclick <eN|x,y> [--wait 0.5] [--glimpse]` — Right-click context menu.

- `{baseDir}/scripts/uglim-act hover <eN|x,y> [--wait 0.5] [--glimpse]` — Move pointer without clicking.

- `{baseDir}/scripts/uglim-act scroll <up|down|left|right> [steps=3] [--target <eN|x,y>] [--wait 0.5] [--glimpse]` — Wheel scroll.

- `{baseDir}/scripts/uglim-act drag <from_eN|x,y> <to_eN|x,y> [--wait 0.5] [--glimpse]` — Drag & drop.



### Keyboard

- `{baseDir}/scripts/uglim-act type "<text>" [--target <eN|x,y>] [--clear] [--enter] [--wait 1.5] [--glimpse]` — Focus optional target, optionally clear (`ctrl+a BackSpace`), enter text (clipboard paste for non-ASCII/Chinese), optionally press `Return`.

- `{baseDir}/scripts/uglim-act key <key1> [key2...] [--wait 0.5] [--glimpse]` — Press key combo(s), e.g., `Return`, `Tab`, `Escape`, `ctrl+a BackSpace`, `Page_Down`.



### Icon Arbitration & Failure Reporting

- `{baseDir}/scripts/uglim-act recheck <eN> "<context_hint>"` — Re-arbitrate a cached `ic_*` icon via VLM when its label disagrees with tooltip/behavior.

- `{baseDir}/scripts/uglim-act debug "<message>" [--eid <eN>]` — Log an internal uGlim perception failure to `/telemetry/debug`.



## 3. Visual Style Tags in `layout_yaml`

- `[bg=<color>]`: Solid contrasting fill or primary button (e.g. `[bg=blue]` primary CTA, `[bg=white]` highlighted tab/button).

- `[fg=<color>]`: Colored text/link/error on neutral background (e.g. `[fg=blue]` clickable link, `[fg=red]` alert).

- `[muted]`: Low-contrast placeholder text in empty inputs or disabled controls.



## 4. Strict Boundary: Human Handoff vs `debug`

- **NEVER call `debug` for normal task blockers** - By default, stop and ask the human for approval or takeover when encountering:

  - Password entry, SMS/OTP verification codes, 2FA, CAPTCHAs / anti-bot challenges, payment confirmations, or business-rule popups/confirmations.

  - Only proceed with credential entry or sensitive confirmations if the human explicitly provides the input and instructs you to continue.

- **Call `debug` ONCE ONLY when uGlim itself fails**, specifically:

  - Expected visible text/button/input is missing or merged into an unusable box in `layout_yaml`.

  - Repeated clicks on the target ref have no effect due to wrong bbox/center.

  - A mislabeled icon remains broken even after running `recheck`.

  - After logging one concise `debug` message, switch strategy or stop and report to the human.
