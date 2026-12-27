---
name: platformer
description: Designs and tunes a 2D platformer controller and levels - jump arc from height and time-to-apex, coyote time, jump buffering, variable jump height, corner correction, run acceleration, readable level layout and checkpoints. Use when the user says "my jump feels floaty", "make a platformer", "tune the jump", "add coyote time", "jump buffer", "the controls feel slippery", "design platformer levels" or "where do checkpoints go".
---

# Platformer

A platformer lives or dies on how the jump feels, and a good jump is designed from the outside in: pick how high and how
fast the jump should be, derive gravity and launch speed from those two numbers, then add the small forgiveness rules
(coyote time, buffering, corner correction) that make the game do what the player meant instead of what they pressed.
Levels are then measured in jump units so every gap is known to be possible.

## Check first

- Engine and how the character moves today: kinematic body with manual velocity (Godot `CharacterBody2D`, Unity
  `Rigidbody2D` set to Kinematic or a custom controller, Phaser Arcade body) or a full physics body. This skill assumes
  you own the velocity each frame. If the project uses forces on a dynamic body, switch to setting velocity directly
  before tuning, or every number below will fight the solver.
- Timestep: are movement updates in a fixed step (60 Hz or 50 Hz) or per render frame with `dt`? All timings here are
  in seconds; convert frames with `frames = seconds * hz`.
- Units: pixels or metres, and the tile size. Write the tile size down; level rules are in tiles.
- Existing tuning values: search for `gravity`, `jump`, `speed` constants and keep them in one data object or
  resource so they can be tuned without code edits.
- Written engine-neutral (TypeScript-style pseudocode). For engine wiring load `godot-character-2d`, `unity-physics`
  or `phaser-physics`, plus `game-juice` and `camera-systems` once the controller feels right.

## Playbook

### 1. Derive the jump from height and time

Pick two numbers with the user: jump height `h` (start at 3.5 tiles for a hero who is 1-1.5 tiles tall) and time to
apex `tApex` (0.35-0.45 s; lower is snappier). Then:

```
gravity      = 2 * h / tApex^2          // downward acceleration while rising
jumpVelocity = 2 * h / tApex            // initial upward speed
fallGravity  = gravity * 1.6            // heavier on the way down (1.4-2.0)
maxFallSpeed = jumpVelocity * 1.3       // terminal velocity
```

Example (sample numbers, 16 px tiles): `h = 56 px`, `tApex = 0.4 s` gives `gravity = 700 px/s^2`,
`jumpVelocity = 280 px/s`. Changing gravity alone later breaks the height; always re-derive from `h` and `tApex`.

Horizontal reach of a full jump at top run speed: `reach = runSpeed * (tApex + sqrt(2*h/fallGravity))`. Record this; it
is the yardstick for level gaps (step 6).

### 2. Run acceleration with separate curves

Express acceleration as time-to-full-speed so it stays readable:

```ts
const T = {
  runSpeed: 150,          // px/s, ~9 tiles/s at 16 px
  accelTime: 0.08,        // seconds from 0 to runSpeed on ground
  decelTime: 0.06,        // seconds from runSpeed to 0 with no input
  turnTime: 0.04,         // reversing direction is faster than starting
  airControl: 0.65,       // multiplier on accel/decel while airborne
};

function moveX(vx: number, input: number, grounded: boolean, dt: number): number {
  const ctl = grounded ? 1 : T.airControl;
  if (input !== 0) {
    const turning = Math.sign(vx) !== 0 && Math.sign(vx) !== Math.sign(input);
    const time = turning ? T.turnTime : T.accelTime;
    return approach(vx, input * T.runSpeed, (T.runSpeed / time) * ctl * dt);
  }
  return approach(vx, 0, (T.runSpeed / T.decelTime) * ctl * dt);
}

function approach(v: number, target: number, step: number): number {
  return v < target ? Math.min(v + step, target) : Math.max(v - step, target);
}
```

"Slippery" means decelTime is too long; "stiff" means accelTime is near zero. Ice is a level modifier that multiplies
both times, not a separate controller.

### 3. Forgiveness timers: coyote time and jump buffer

Two timers, both counted down every update:

```ts
const COYOTE = 0.1;        // 0.08-0.12 s: can still jump just after leaving a ledge
const BUFFER = 0.12;       // 0.1-0.15 s: a press just before landing still counts

let coyoteLeft = 0, bufferLeft = 0, jumping = false;

function update(dt: number) {
  coyoteLeft = grounded ? COYOTE : Math.max(0, coyoteLeft - dt);
  bufferLeft = input.jumpPressed ? BUFFER : Math.max(0, bufferLeft - dt);

  if (bufferLeft > 0 && coyoteLeft > 0) {
    vy = -jumpVelocity;      // y grows downward in most 2D engines
    bufferLeft = 0;
    coyoteLeft = 0;          // prevents a double jump from the coyote window
    jumping = true;
  }
}
```

Clear `coyoteLeft` when the jump fires, or the player gets a free second jump inside the window.

### 4. Variable jump height

Releasing the button early should cut the jump. Pick one method and keep it:

```ts
const JUMP_CUT_GRAVITY = 3.0;   // gravity multiplier while rising with the button released

function applyGravity(dt: number) {
  let g = gravity;
  if (vy > 0) g = fallGravity;                                  // falling
  else if (jumping && !input.jumpHeld) g = gravity * JUMP_CUT_GRAVITY;  // released early
  vy = Math.min(vy + g * dt, maxFallSpeed);
  if (vy >= 0) jumping = false;
}
```

Minimum jump height with this setting is roughly `h / JUMP_CUT_GRAVITY` when released on the first frame. The
alternative (multiply `vy` by 0.5 on release) is simpler but gives a visible kink at the release point.

Optional apex hang: when `abs(vy) < 40` and the button is held, use `gravity * 0.5`. It gives a moment of control at the
top and is common in precision platformers.

### 5. Corner correction

When the head clips a ceiling corner by a few pixels, slide the player sideways instead of stopping the jump. Same idea
for a foot catching a ledge lip while dashing.

```ts
const CORNER_PX = 5;   // about a third of a 16 px tile

function tryCornerCorrect(): boolean {
  if (vy >= 0) return false;                       // only while rising
  for (let off = 1; off <= CORNER_PX; off++) {
    for (const dir of [-1, 1]) {
      if (!collidesAt(x + dir * off, y + vy * dt)) {
        x += dir * off;                            // nudge out, keep vertical speed
        return true;
      }
    }
  }
  return false;                                    // real ceiling: vy = 0
}
```

Call it before zeroing `vy` on a ceiling hit. Prefer the nudge in the direction the player is already moving when both
sides are free.

### 6. Level readability in jump units

Measure the controller, then build levels against those numbers (record them in the GDD):

| Measure | Rule of thumb |
|---|---|
| Max jump height | Standard ledges at 60-80% of it; full-height ledges only as deliberate challenges |
| Max gap (running) | Normal gaps at 50-75% of `reach`; anything over 90% is an expert jump |
| Standing gap | Teach the first gaps so they work from a standstill |
| Landing zones | At least 2 tiles wide early, 1 tile later |
| Ceiling over jump path | At least 1 tile above apex or the cut makes jumps feel random |

Readability rules:
- One new idea per screen: introduce safely (no death below), test it, then combine it with something known.
- Hazards contrast with the background in shape and value, not only colour; walkable surfaces share one visual language.
- Leave a sightline: the camera should show where the player lands before they commit. Load `camera-systems` for
  look-ahead and vertical framing.
- Mark one-way platforms and breakable blocks with a consistent edge or crack pattern.

### 7. Checkpoints and respawn

- Spacing: every 30-60 seconds of expected play, and always right after a hard section, never right before it.
- Respawn in under one second, with no menu. Death time is the biggest friction cost in a hard platformer.
- Save the checkpoint as an id plus the level state you want to keep (collected coins kept, enemies reset). Load
  `save-systems` when checkpoints must survive quitting.
- Give the respawn a short invulnerability (0.5 s) and put the spawn point on safe, flat ground away from enemies.

### 8. Tune with a debug overlay

Draw the predicted jump arc from the current position, show `vy`, coyote and buffer timers, and expose the tuning
object to a live panel or hot-reloaded file. Record before/after values whenever the user says how it feels.

## Pitfalls

| Symptom | Cause | Fix |
|---|---|---|
| Jump feels floaty | Same gravity up and down, or `tApex` above 0.5 s | Add `fallGravity` at 1.5-2x; lower `tApex`, re-derive |
| Jump height changes with frame rate | Gravity applied per frame without `dt`, or variable step | Move physics to a fixed step; multiply by `dt` |
| Occasional double jump off ledges | Coyote timer not cleared when the jump fires | Zero `coyoteLeft` on jump |
| Presses before landing are ignored | No input buffer, or buffer read only on the press frame | Keep `bufferLeft` and check it every update |
| Player sticks to walls mid-air | Friction on the side of the collider | Zero friction material on the player, or resolve X separately from Y |
| Short taps still give a full jump | Variable jump only checks release on the press frame | Check `jumpHeld` every update while rising |
| Player catches on tile seams | Box collider over a grid of separate tile colliders | Merge tile colliders, or use a capsule/rounded bottom |
| A gap is impossible for some players | Gap built by eye, not from `reach` | Re-measure and keep normal gaps at 50-75% of `reach` |

## Done when

- [ ] Jump numbers derive from `h` and `tApex` in one tuning object; changing either keeps the other true.
- [ ] Coyote time, jump buffer and variable height all work, verified by a test or the debug overlay at 30 and 144 fps.
- [ ] Corner correction nudges the player around ceiling corners within the set pixel range.
- [ ] Measured max height and `reach` are written down, and every gap in the current levels is within them.
- [ ] Checkpoints are 30-60 s apart, respawn takes under 1 s and puts the player on safe ground.
- [ ] The user has played it and said how it feels; the values they approved are committed.
