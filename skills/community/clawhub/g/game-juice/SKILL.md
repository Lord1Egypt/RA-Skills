---
name: game-juice
description: Adds game feel to actions - hit-stop, screen shake, squash and stretch, flashes, particles, easing, layered sound and controller rumble - planned with a per-event juice budget so the game stays readable, plus reduce-motion and flash settings. Use when the user says "make it feel better", "add juice", "game feels flat", "hits have no impact", "add hit stop", "freeze frame", "squash and stretch", "hit flash", "make the button feel nice", "add rumble" or "too much screen shake".
---

# Game juice

Juice is feedback that tells the player "that worked, and it mattered". It works when each event gets a small,
deliberate bundle of effects sized to how important the event is, and it fails when everything shakes and flashes
equally. Plan juice as a budget per event, build each effect as a reusable call, and route every effect through one
settings object so players can turn motion and flashes down.

## Check first

- **The core action loop.** List the 5-10 most frequent events (shoot, hit, jump, land, pick up, take damage, die,
  menu confirm). These are where juice pays off.
- **Time handling.** Find how the game pauses or scales time (Godot `Engine.time_scale`, Unity `Time.timeScale`,
  Unreal global time dilation, a web loop's `dt`). Hit-stop needs gameplay time separate from UI/audio time.
- **Existing tween and particle tools.** Godot `Tween` and `GPUParticles2D/3D`, Unity DOTween or coroutines and the
  Particle System/VFX Graph, Unreal Timelines and Niagara, web: a small tween function. Use what is there.
- **Settings menu.** Juice options go into the accessibility settings (see `game-accessibility`, `hud-and-menus`).

## Playbook

### 1. Write the juice budget first

One row per event. Bigger events get more channels and longer durations; frequent events stay small.

| Event (sample) | Frequency | Hit-stop | Shake (trauma) | Flash | Scale pop | Particles | Sound layers | Rumble |
|---|---|---|---|---|---|---|---|---|
| Shoot | very high | - | 0.05 | muzzle only | gun 0.9x recoil | 3-6 sparks | 1 + pitch jitter | - |
| Enemy hit | high | 40 ms | 0.15 | enemy white 60 ms | enemy squash | 8-12 | 2 | weak 60 ms |
| Enemy killed | medium | 80 ms | 0.3 | - | - | 20-30 + debris | 3 | 120 ms |
| Player hurt | low | 100 ms | 0.4 | screen edge red 150 ms | - | 10 | 2 + voice | strong 200 ms |
| Pick up coin | high | - | - | - | coin pop 1.3x | 5 sparkle | 1, rising pitch on streak | - |
| Menu confirm | low | - | - | button tint | 0.95x then 1.0x | - | 1 | - |

The numbers are starting values. Rules that keep it readable:

- **The game must read with juice off.** Damage, danger and state come from clear sprites, UI and sound; juice
  only amplifies.
- **Player-caused events get less than events that happen to the player.** Your own shots shake little; getting hit
  shakes more.
- **Cap simultaneous effects:** at most one hit-stop running (take the longest, do not add), trauma clamped to 1,
  particle count per effect type capped, at most 2-3 sounds of the same type at once (see `audio-mixing`).
- Change one row, play for five minutes, then decide. Juice is tuned by feel, never all at once.

### 2. Route everything through one settings object

```ts
const juice = {
  shakeScale: 1.0,    // 0..1, slider "Screen shake"
  flashes: true,      // toggle "Flashing effects"
  reduceMotion: false,// toggle "Reduce motion": no camera bob, no zoom punches, shake capped
  hitStop: true,
  rumbleScale: 1.0,   // 0..1, slider "Vibration"
};
const motion = () => (juice.reduceMotion ? Math.min(juice.shakeScale, 0.25) : juice.shakeScale);
```

Every effect below reads these. Default them to on, and show them in the first-launch settings or the options menu.

### 3. Hit-stop (freeze frames)

A few frames of frozen gameplay on impact sells weight. Freeze gameplay time only, never UI, audio or input
buffering:

```ts
let hitStopLeft = 0;
function hitStop(seconds: number) {          // 0.03-0.12 s; scale with damage
  if (!juice.hitStop) return;
  hitStopLeft = Math.max(hitStopLeft, seconds); // longest wins, never stack
}
function frame(realDt: number) {
  let gameDt = realDt;
  if (hitStopLeft > 0) { hitStopLeft -= realDt; gameDt = 0; }
  updateGameplay(gameDt);   // physics, AI, animation
  updateUI(realDt);         // menus, HUD tweens, input buffers keep running
}
```

- Freezing only the attacker and victim (local hit-stop) keeps the rest of a busy screen moving; good for many
  simultaneous hits.
- Keep the hit flash and sound starting **on** the frozen frame; that is what makes the freeze read as impact.
- In engines that use a global time scale, restore it from a timer that runs on real/unscaled time, or the game
  stays frozen forever.

### 4. Screen shake

Use the trauma model in `camera-systems` (one value, squared, smooth noise, decays). Multiply by `motion()`.
Directional kicks (a short push away from the impact) read better than random shake for gunfire.

### 5. Squash and stretch

Scale on landing, jumping and being hit, then spring back. Keep the area roughly constant so it looks elastic,
not like it shrinks:

```ts
function squash(e: Entity, amount: number) {   // amount 0.2-0.35 for landing
  e.scaleY = 1 - amount;
  e.scaleX = 1 / e.scaleY;                       // keeps area constant
}
function updateSquash(e: Entity, dt: number) {   // relax back to 1 frame-rate independently
  const k = 1 - Math.exp(-18 * dt);              // 18/s is a starting value
  e.scaleX += (1 - e.scaleX) * k;
  e.scaleY += (1 - e.scaleY) * k;
}
```

- Scale from the feet (pivot at the bottom) for landing and jumping, from the centre for hits.
- Stretch on jump take-off (scaleY 1.2), squash on landing scaled by fall speed.
- Visual only: never scale the collision shape.
- For pixel art, squash by whole pixels or swap to drawn squash frames; fractional scaling smears pixels.

### 6. Flashes

- **Hit flash:** draw the sprite pure white (or a tint) for 50-80 ms. Use a shader parameter (`flash_amount`
  0..1, mix sprite colour toward white) rather than swapping textures.
- **Screen flash:** a full-screen quad, alpha 0.3-0.6, fading over 100-200 ms. Use sparingly.
- With `juice.flashes` off: replace screen flashes with nothing and sprite flashes with an outline or a short tint.
- Photosensitivity: never flash the screen more than **three times in any one second**, and avoid large saturated
  red flashes. Repeating hit flashes on many enemies count when they cover a large part of the screen.

### 7. Easing: nothing moves linearly

```ts
const ease = {
  outCubic:   (t: number) => 1 - Math.pow(1 - t, 3),           // UI slides in, things settle
  inCubic:    (t: number) => t * t * t,                        // things leaving the screen
  inOutCubic: (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2),
  outBack:    (t: number) => { const c1 = 1.70158, c3 = c1 + 1;           // slight overshoot: pops
                               return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2); },
  outElastic: (t: number) => (t === 0 || t === 1) ? t
               : Math.pow(2, -10 * t) * Math.sin((t * 10 - 0.75) * (2 * Math.PI) / 3) + 1,
};
// value = from + (to - from) * ease.outBack(clamp(elapsed / duration, 0, 1))
```

- UI: 0.15-0.3 s, `outCubic` in, `inCubic` out. Pops (coins, damage numbers, buttons): `outBack`, 0.2 s.
- `outElastic` is loud; use it for rare celebrations only.
- Reduce motion: shorten or skip translation/scale tweens, keep fades.

### 8. Particles

- Burst on impact in the hit direction (a cone, not a sphere), with 2-3 sizes and a short life (0.2-0.6 s).
- Add a little lasting evidence: debris, scorch decals, shells. Pool and cap them (see `performance-budgets`).
- Particles inherit a bit of the hit's velocity; gravity on debris, none on sparks.
- Keep particle colours distinct from projectile colours so bullets never hide in sparks.

### 9. Sound layering

A satisfying hit is usually 2-3 short layers that start together:

- **Transient** (click, crack; first 10-30 ms) for the moment of contact,
- **body** (thump, impact) for weight,
- **tail** (debris, ring-out) for size, only on big events.

Randomise pitch (+/- 5-10%) and volume (+/- 1-2 dB) per play and use round-robin variations so repeats do not
sound mechanical. Rising pitch on streaks (each coin in a chain plays a semitone higher, reset after 1 s) is cheap
and very effective. Mixing, ducking and voice limits are in `audio-mixing`; placeholder sounds in `sfx-synthesis`.

### 10. Controller rumble

- Two motors on most pads: the **low-frequency** (strong, left) motor for heavy thuds, the **high-frequency**
  (weak, right) motor for buzzes and texture.
- Short pulses (40-200 ms) for events; long rumble only for sustained states (engine, earthquake), at low strength.
- Always scale by `juice.rumbleScale`, and stop all rumble on pause, menu open and focus loss.

Per engine:

- Godot 4: `Input.start_joy_vibration(device, weak, strong, duration)`, `Input.stop_joy_vibration(device)`.
- Unity Input System: `Gamepad.current?.SetMotorSpeeds(low, high)`, then `SetMotorSpeeds(0, 0)` from a timer;
  `ResetHaptics()` on pause.
- Unreal: a Force Feedback Effect asset played with `APlayerController::ClientPlayForceFeedback`, or
  `PlayDynamicForceFeedback` for code-driven values.
- Web: `gamepad.vibrationActuator?.playEffect("dual-rumble", { duration: 120, strongMagnitude: 0.8,
  weakMagnitude: 0.3 })` where supported (Chromium-based browsers); feature-check first.

## Engine notes

- **Godot 4:** `create_tween().tween_property(node, "scale", Vector2.ONE, 0.2).set_trans(Tween.TRANS_BACK)
  .set_ease(Tween.EASE_OUT)`. For hit-stop, set `Engine.time_scale = 0.0` and restore it with
  `get_tree().create_timer(t, true, false, true)` (the last argument ignores time scale), or freeze only the
  involved nodes with `process_mode`. Load `godot-animation`.
- **Unity:** hit-stop with `Time.timeScale = 0` and restore in a coroutine using `WaitForSecondsRealtime`; UI
  animations should use unscaled time. Flash via a material property block. Load `unity-ui-toolkit` for UI tweens.
- **Unreal:** `UGameplayStatics::SetGlobalTimeDilation` (hit-stop, restore with a real-time timer) or
  `CustomTimeDilation` on the two actors involved; flashes via a dynamic material instance parameter; Niagara for
  particles.
- **Web:** keep separate `realDt` and `gameDt` in the loop (load `canvas-game-loop`); hit flash with
  `ctx.globalCompositeOperation = "source-atop"` filling white over the sprite on an offscreen canvas.

## Pitfalls

| Symptom | Cause | Fix |
|---|---|---|
| Game stays frozen after a hit | Hit-stop timer runs on scaled time | Restore time scale from a real-time timer |
| Combat is unreadable in big fights | Every event at full juice, effects stacking | Budget per event, longest hit-stop wins, trauma clamp, particle caps |
| Hits feel weak despite shake | Shake without hit-stop, flash or a transient sound | Add 40-80 ms hit-stop + white flash + click layer on the same frame |
| Squash looks like the sprite shrinks | Only one axis scaled | `scaleX = 1 / scaleY` |
| Player gets stuck after landing squash | Collision shape scaled with the sprite | Scale a visual child only |
| Same sound over and over is grating | No variation | Pitch/volume randomisation + round robin |
| Rumble continues in the pause menu | Motors never stopped | Stop rumble on pause, menu and focus loss |
| Players report headaches or nausea | Strong shake, zoom punches, screen flashes with no options | Shake slider, reduce motion, flashes toggle; max 3 flashes per second |

## Done when

- [ ] A juice budget table exists for the main events and the implementation matches it.
- [ ] With all juice turned off, every event is still readable from art, UI and sound.
- [ ] Hit-stop never stacks and never freezes UI, audio or input buffering.
- [ ] Screen shake slider (0-100%), reduce-motion toggle, flashing-effects toggle and vibration slider exist and
      each one changes what it says.
- [ ] No full-screen flash pattern exceeds three flashes per second.
- [ ] Repeated sounds vary in pitch/volume, and rumble stops on pause.
- [ ] Frame time stays inside budget in the busiest fight (see `performance-budgets`).
