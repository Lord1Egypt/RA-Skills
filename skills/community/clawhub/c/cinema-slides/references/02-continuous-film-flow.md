# 02 — Real-Second Beat Clock, Zero-Chrome & Transition-Safe Typography

Continuous cinema pacing breaks down whenever camera interpolation snaps exponentially (`s = mix(s, sTarget, ...)`), persistent timeline bars sit at the bottom of the screen, or two chapters' titles overlap during a spatial handoff.

## 1. Real-Second Beat Choreography Clock

Every beat `b` defines real durations `{ dur: 3.5–7.5, hold: 1.0–2.5, delay? }` and steps `p[b] ∈ [0..1]` and `_since[b]`:
- **`st.at(b)`**: elapsed beat seconds `[0..dur]`.
- **`st.k(b, t0, t1, ease)`**: sub-phase `[0..1]` inside beat seconds `[t0, t1]`.
- **`st.cue(id, beat, tSec, fn)`**: one-shot frame-accurate trigger firing strictly when `st.at(beat)` crosses `tSec` forward; suppressed automatically during `pausedClock` (`test.seek`) and silent `warm`/`captureSnapshot` passes, and automatically re-armed when rewinding before `tSec`. Use this inside `render()` to lock physical foley (`snap`, `thud`, `water`, `chime`) to visible impacts to the millisecond.
- **`st.t`**: continuous runtime for subtle camera drift (`motionDelta >= 0.04`, `intraBeatDelta >= 0.008`).
- **`st.exit` & `st.enter`**: `[0..1]` handoff progress driving **Cut-on-Motion** continuity — accelerate exits with **`Ease.in2`** / minimal exit hold (`hold <= 0.7s` before kinetic cuts) and carry residual velocity into Act B with **`Ease.out3`** instead of braking to zero, waiting 3 seconds, and restarting from rest.
- **Visual Breathing Room Without Bloat (`PACING_BLOAT_RISK`)**: Reserve `1.5–2.5s` of unhurried, wordless motion on major reveals (`capsOn === 0`), while keeping beats tight (`3.5–7.5s` default). Never stretch static or slow camera drift past `8s` just to pad runtime (`PACING_BLOAT_RISK`).
- **Semantic Easing Alignment ("缓动曲线匹配叙事语义")**: Match mathematical easing to narrative meaning — if the beat depicts an *accelerating* chain reaction ("faster every round"), drive progress with a true monotonically accelerating curve (e.g., `Math.pow(u, 2.2)` or exponential ramp), NEVER a decelerating `Ease.out*` curve that visually slows down while the caption claims acceleration.

Never use `s = mix(s, sTarget, dt * tempo)` snaps without real-second beat durations (`EXPONENTIAL_SNAP_RISK`).

---

## 2. WebGL Typography with Transition Mutex & CJK Kinsoku (`capsOn <= 1`)

Rasterize active captions into `capTex` **dynamically sized to live FBO aspect ratio** (`capW × capH`, `aspect < 1.05` portrait auto-centering + responsive CJK kinsoku wrapping via `wrapLines` so punctuation like `。，、；：！？）》】` NEVER orphans alone on a new line) and alpha-blend inside each scene's HDR FBO **before handoff compositing and 35mm post-processing** — never lock `capCanvas` to `1920×1080` across portrait phones. Optional `#in3d` world callout pins (`xPct%, yPct%`) are **topic-native** — use them in technical/data talks, and omit clinical decimal HUD counters (`×6.2`) when they break mood in poetic/philosophical essays:
- Outgoing captions fade out early (`1.0 - smoothstep(0.0, 0.32, st.exit)`) so outgoing text clears completely before midpoint `0.5`.
- Incoming captions wait for settle (`smoothstep(0.68, 1.0, st.enter)`, Beat 0 `tIn >= 0.5`) so two titles NEVER fight mid-handoff (`TRANSITION_DOUBLE_CAPTION_RISK`).
- Support true light/dark ink polarity: over bright daylight, white-room, or warm paper worlds, use crisp dark ink (`darkInk: true` with subtle bright paper halo) instead of slapping a heavy `0.8+` black gradient slab across the lower half of a luminous image. Include **≥ 2 Zero-Text Cinematic Beats** (`capsOn === 0`) alongside varied placement (`left-low`, `right-low`, `center-low`, `center-hero`) and kinetic styles (`cap-rise`, `cap-blur`, `cap-track`).

---

## 3. Strict Zero-Chrome Stage, Protected `scene.pointer` & Drawer Hygiene

- **One Full-Window Picture**: Keep `<header>`, `<footer>`, bottom progress bars, segmented timelines, chapter counters, timecodes, and copy like `"开始放映"` / `"交互电影"` completely absent (`PLAYER_CHROME_VIOLATION` / `VISIBLE_CHROME_VIOLATION`). Add `touch-action: none` on `canvas#stage`.
- **Tap-vs-Drag, Interrupt & Rapid-Scrub Hygiene on `scene.pointer(type, nx, ny, st)`**: On interactive beats, modulate controls ONLY after drag displacement crosses `> 8px` (`dragMoved = true`, extending `pointerHoldUntil`), while short clicks/taps (`< 8px`, excluding opening-title audio unlock `suppressTap`) MUST still advance to the next beat cleanly — never let `pointer('down') => true` swallow normal taps across the whole screen! Always wire `pointercancel` to clear `mouse.down`/`dragMoved`/`dragCaptured` so interrupted touch or trackpad gestures never lock input, cleanly settle passed/future beat progress `p[]` on rapid manual `advance()`/`back()`, and reset interactive scene state cleanly when rewinding past an interactive beat.
- **Drawer Hygiene (`DRAWER_ESCAPE_BROKEN`)**: `Escape` MUST close any open `.notes` / `.over` / `.help` drawer; clicking outside an open drawer closes the drawer instead of advancing; open drawers pause `auto`; choosing a chapter in Overview (`jump()`) calls `scenes[cur].enter()` with `delayMs: 0` so the musical score updates immediately. Include `C` (captions) and `F` (fullscreen) hotkeys.
