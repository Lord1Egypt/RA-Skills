# Second displays and mirrored windows

For an app that puts a window on a chosen monitor (teleprompter, presenter screen, kiosk) or shows
the same content in two windows at once. The examples come from a teleprompter with a floating overlay.

## Naming monitors

Tauri's `Monitor::name()` is not something to show a user, or to remember a monitor by:

- Windows: the GDI device name, `\\.\DISPLAY2`. It changes when a cable moves to another port.
- macOS (tao): `"Monitor #<id>"`.

Get the real names in `platform/` and match them to Tauri's monitors:

- **Windows**: `GetDisplayConfigBufferSizes` + `QueryDisplayConfig(QDC_ONLY_ACTIVE_PATHS)`.
  For each path, call `DisplayConfigGetDeviceInfo` twice:
  - `DISPLAYCONFIG_DEVICE_INFO_GET_SOURCE_NAME` returns `viewGdiDeviceName`, which equals Tauri's `name()`. That is the join key.
  - `..._GET_TARGET_NAME` returns `monitorFriendlyDeviceName`, the EDID name such as "LG HDR 4K" or "Elgato Prompter".

  Needs `windows` with `features = ["Win32_Devices_Display", "Win32_Foundation"]` as a Windows-only dependency.
- **macOS**: `NSScreen::screens(mtm)` and `localizedName()`. Needs `objc2-app-kit` features `NSScreen` and `objc2-core-foundation`, plus `objc2` for `MainThreadMarker`.
  - There is no shared id, so match on the top-left corner in physical pixels: `x = origin.x * scale` and `y = (primary_height - (origin.y + height)) * scale`. Screen frames are bottom-left based, and tao reports the CG origin × scale. Allow ±2 px.
  - AppKit may only be read on the main thread. When there is no `MainThreadMarker`, use `app.run_on_main_thread` plus an `mpsc` channel with `recv_timeout`. Call it from a `spawn_blocking` command, never from the main thread.
- Fall back to "Display N" and treat generic names as meaningless when matching.

## Remembering the chosen display

- Store `{ id, name, width, height }`.
- Resolve in this order:
  1. same size and same (non-generic) name
  2. same size and same id
  3. same non-generic name
  4. a detected device (by name, or a known panel size such as the Elgato Prompter's 1024×600) that is not the primary display
- Never guess between ordinary monitors.
- Keep the resolver a pure function with unit tests: a moved cable keeps the choice, and an unplugged choice falls back.

## The output window

- Declare it in `tauri.conf.json` with:
  - a label of its own
  - `visible: false`, `decorations: false`
  - `backgroundColor: "#000000"`, `shadow: false`
  - `alwaysOnTop`, `skipTaskbar`, `focus: false`
- Give it its own capability file.
- To show it, `set_position` + `set_size` to the monitor's physical bounds, then `show()`, then set position and size **again**: moving onto a display with another scale factor resizes the window.
- Hot-plug: poll `available_monitors()` every ~2 s, but only while the output is wanted and showing. Re-apply only when the resolved target changed (compare an `On{id,x,y,w,h} | Missing | Off` state).
- When the display is missing, show the content somewhere visible, plus a one-time notice on the transition into "missing", not on every poll.
- Device-specific defaults: the Elgato Prompter flips the picture in hardware, so the app must **not** mirror on it by default. Keep mirror and text size per output.

## Two windows showing the same scrolling content

The windows wrap differently (different widths and text sizes), so pixel offsets mean nothing across them.

- **Exactly one window leads**:
  - It scrolls and reports position/state to the backend.
  - It broadcasts a **fractional word index**: the word at the reading line, plus the fraction of the way down that line, interpolated across the line's words.
  - Relay it through a command that `emit_to`s the other window label, at about 30 Hz, only while both windows are visible.
- **The follower**:
  - Inverts the mapping (`topForProgress`) and eases toward it.
  - Never reports position or side effects (auto-pause, "block reached"), but toggles its own visual state locally.
  - Clears its follow target on a backend seek, so a stale broadcast can't pull it back.
- **Hand scroll on the follower**: wait until the hand stops (~400 ms), then send one seek to the backend. It then moves every window there. Seeking on every scroll tick fights the user.
- **Drift on switching**: if positions snap to "start of the line being read", every window that takes over re-snaps to *its* line start, and the position walks backwards on each switch. Fix: a window doesn't report while the backend's position already lies on its reading line.
- Choose the leader from which windows are visible (emit an `outputs` event from the backend). A hidden window must never lead: its rAF is throttled and its layout is stale.
- When a hidden window is shown, emit a non-smooth seek to the current position so it starts aligned.

## Verifying without the device

- Pick an ordinary monitor as the teleprompter in settings and run the real flow:
  - fallback with nothing connected
  - Both mode
  - playback sync: sample both windows' progress over CDP, which should agree within a fraction of a word
  - a hand scroll on the follower
  - repeated output switches, where the position must not move
- It covers that monitor while running, so keep the test short and switch back afterwards.
- Run the macOS `cargo clippy --all-targets` and `cargo test` on a Mac against a temp copy of the sources, with `CARGO_TARGET_DIR` pointing at the clone's existing `target` so the clone stays clean and the build stays warm.
