---
name: godot-character-2d
description: Build responsive CharacterBody2D controllers in Godot 4 - a side-view platformer with acceleration, coyote time, jump buffering, variable jump height, slopes and drop-through one-way platforms, plus a top-down 8-way mover. Use when "make a 2D platformer player", "jump feels floaty", "add coyote time", "jump buffer", "player slides down slopes", "drop through platform", "top-down movement", or "character sticks to walls" in Godot.
---

# 2D character controllers (CharacterBody2D)

`CharacterBody2D` gives you collision-aware movement through `velocity` and `move_and_slide()`; everything that
makes it feel good is your code. The one idea: derive gravity and jump speed from **design numbers** (jump height
and time to apex), and forgive the player's timing with short coyote and buffer windows.

## Check first

- Written for **Godot 4.4+** (same API from 4.0; 4.7 adds `CollisionShape2D.one_way_collision_direction`).
  Godot 3 `KinematicBody2D` + `move_and_slide(velocity, Vector2.UP)` must be ported: set `velocity`, call
  `move_and_slide()` with no arguments.
- Input actions: open `project.godot` `[input]`. This skill uses `move_left`, `move_right`, `move_up`,
  `move_down`, `jump`. Reuse existing action names if the project has them; otherwise add these in
  Project Settings > Input Map with keyboard and gamepad bindings.
- Pixel scale: numbers below are **starting values** for a character about 16x24 px in a 320x180 or 640x360 game.
  For 1080p-scale art multiply distances and speeds by roughly 3-4.
- Collision layers: see `godot-physics` for the layer table. Here: layer 1 world, layer 2 player,
  layer 3 one-way platforms (sample assignment; reuse the project's own).

## Playbook

### 1. Scene

```
Player (CharacterBody2D)  script: player.gd   collision_layer = 2   collision_mask = 1 + 3 (bits 1 and 3)
├── CollisionShape2D       CapsuleShape2D or RectangleShape2D with slightly rounded feet
├── AnimatedSprite2D
└── Camera2D (optional)    position_smoothing_enabled = true
```

A capsule (or a rectangle a few pixels narrower than the sprite) avoids catching on tile seams.

### 2. Platformer controller

```gdscript
class_name PlatformerPlayer
extends CharacterBody2D

# Starting values - tune by feel in the Inspector.
@export_group("Run")
@export var max_speed: float = 140.0          # px/s
@export var ground_accel: float = 1200.0      # px/s^2
@export var ground_friction: float = 1600.0
@export var air_accel: float = 800.0
@export var air_friction: float = 400.0
@export_group("Jump")
@export var jump_height: float = 48.0         # px at apex with jump held
@export var time_to_apex: float = 0.36        # s
@export var time_to_fall: float = 0.28        # s; shorter than apex = less floaty
@export var max_fall_speed: float = 420.0
@export var jump_cut: float = 0.45            # velocity kept when jump is released early
@export var coyote_time: float = 0.10         # s after leaving a ledge where jump still works
@export var jump_buffer: float = 0.12         # s a press is remembered before landing

const ONE_WAY_LAYER: int = 3

var _jump_velocity: float
var _rise_gravity: float
var _fall_gravity: float
var _coyote_left: float = 0.0
var _buffer_left: float = 0.0

func _ready() -> void:
	_recalculate_jump()
	floor_snap_length = 6.0          # keep contact when walking down slopes and steps
	floor_constant_speed = true      # same speed up and down slopes
	floor_max_angle = deg_to_rad(50.0)

func _recalculate_jump() -> void:
	# From h = g * t^2 / 2 and v = g * t.
	_rise_gravity = 2.0 * jump_height / (time_to_apex * time_to_apex)
	_fall_gravity = 2.0 * jump_height / (time_to_fall * time_to_fall)
	_jump_velocity = -_rise_gravity * time_to_apex

func _physics_process(delta: float) -> void:
	var on_floor: bool = is_on_floor()

	# Timers
	_coyote_left = coyote_time if on_floor else maxf(_coyote_left - delta, 0.0)
	if Input.is_action_just_pressed(&"jump"):
		_buffer_left = jump_buffer
	else:
		_buffer_left = maxf(_buffer_left - delta, 0.0)

	# Drop through one-way platform: down + jump while standing on one
	if on_floor and _buffer_left > 0.0 and Input.is_action_pressed(&"move_down") and _on_one_way():
		_buffer_left = 0.0
		_drop_through()
	# Jump (buffered press + coyote window)
	elif _buffer_left > 0.0 and _coyote_left > 0.0:
		velocity.y = _jump_velocity
		_buffer_left = 0.0
		_coyote_left = 0.0

	# Variable height: cut upward speed when the button is released
	if Input.is_action_just_released(&"jump") and velocity.y < 0.0:
		velocity.y *= jump_cut

	# Gravity: lighter going up, heavier coming down
	if not on_floor:
		var g: float = _rise_gravity if velocity.y < 0.0 else _fall_gravity
		velocity.y = minf(velocity.y + g * delta, max_fall_speed)

	# Horizontal
	var dir: float = Input.get_axis(&"move_left", &"move_right")
	var accel: float
	if dir != 0.0:
		accel = ground_accel if on_floor else air_accel
	else:
		accel = ground_friction if on_floor else air_friction
	velocity.x = move_toward(velocity.x, dir * max_speed, accel * delta)

	move_and_slide()

	# Bonk: stop rising when hitting a ceiling
	if is_on_ceiling() and velocity.y < 0.0:
		velocity.y = 0.0

func _on_one_way() -> bool:
	for i in get_slide_collision_count():
		var col := get_slide_collision(i)
		var body := col.get_collider() as CollisionObject2D
		if body and body.get_collision_layer_value(ONE_WAY_LAYER) and col.get_normal().dot(up_direction) > 0.7:
			return true
	return false

func _drop_through() -> void:
	set_collision_mask_value(ONE_WAY_LAYER, false)
	position.y += 1.0                                   # leave the surface this frame
	await get_tree().create_timer(0.2, false, true).timeout
	set_collision_mask_value(ONE_WAY_LAYER, true)
```

Why these choices:
- `is_on_floor()` read **before** `move_and_slide()` reflects last frame's contact, which is what coyote time needs.
- The buffer covers presses slightly before landing; coyote covers presses slightly after leaving a ledge.
- `move_and_slide()` does not snap to the floor while velocity points away from it, so jumps are not eaten by
  `floor_snap_length`.
- If you change `jump_height` or times at runtime, call `_recalculate_jump()`.

### 3. Slopes

| Property | Starting value | Effect |
|---|---|---|
| `floor_max_angle` | 45-50 deg | Steeper surfaces count as walls |
| `floor_snap_length` | 4-8 px | Sticks to the ground going down slopes; 0 makes the player bounce off slope crests |
| `floor_stop_on_slope` | true (default) | No sliding down when idle on a slope |
| `floor_constant_speed` | true | Same horizontal speed up and down |
| `floor_block_on_wall` | true (default) | Prevents climbing steep walls by pushing into them |
| `safe_margin` | 0.08 (default) | Raise slightly (0.1-0.2) if the body jitters against tile seams |

### 4. One-way platforms

1. Platform: `StaticBody2D` (or a TileSet physics layer) on collision layer 3, its `CollisionShape2D` with
   `one_way_collision = true`. The arrow in the editor points up = the side you can pass through from below.
2. Use a thin `SegmentShape2D` or flat rectangle; `one_way_collision_margin` (default 1) can be raised to 4-8 if
   fast-falling players fall through.
3. For tiles: in the TileSet physics layer, select the tile's polygon and enable One Way in the TileSet editor.
4. 4.7+: `one_way_collision_direction` lets the pass-through side point in any direction.
5. Drop-through is in the controller above: disable the mask bit briefly instead of moving the platform.

### 5. Top-down mover

```gdscript
class_name TopDownPlayer
extends CharacterBody2D

@export var max_speed: float = 120.0     # starting value, px/s
@export var accel: float = 900.0
@export var friction: float = 1100.0

func _ready() -> void:
	motion_mode = CharacterBody2D.MOTION_MODE_FLOATING   # no floor/wall/ceiling logic, no gravity
	wall_min_slide_angle = deg_to_rad(15.0)               # slide along walls instead of sticking

func _physics_process(delta: float) -> void:
	var input: Vector2 = Input.get_vector(&"move_left", &"move_right", &"move_up", &"move_down")
	if input != Vector2.ZERO:
		velocity = velocity.move_toward(input * max_speed, accel * delta)
	else:
		velocity = velocity.move_toward(Vector2.ZERO, friction * delta)
	move_and_slide()
```

`Input.get_vector` already normalizes diagonals and applies the action deadzones. For 8-direction sprites pick the
animation from `input` (not `velocity`) so the facing changes instantly.

### 6. Facing and animation hookup

```gdscript
@onready var _sprite: AnimatedSprite2D = $AnimatedSprite2D

func _update_animation() -> void:          # call at the end of _physics_process
	if absf(velocity.x) > 1.0:
		_sprite.flip_h = velocity.x < 0.0
	if not is_on_floor():
		_sprite.play(&"jump" if velocity.y < 0.0 else &"fall")
	elif absf(velocity.x) > 5.0:
		_sprite.play(&"run")
	else:
		_sprite.play(&"idle")
```

`play()` with the current animation name does not restart it, so calling it every frame is fine. More: wall
jump, dash and moving platforms in [references/extras.md](references/extras.md).

## Pitfalls

| Symptom | Cause | Fix |
|---|---|---|
| Jump feels floaty | Same gravity up and down, long apex time | Use `time_to_fall < time_to_apex`; lower `time_to_apex` |
| Jump ignored when pressed just before landing | No buffer | Keep `jump_buffer` around 0.1 s |
| Can't jump right after running off a ledge | No coyote time | `coyote_time` 0.08-0.12 s |
| Player bounces down slopes or stairs | `floor_snap_length` 0 or too small | 4-8 px (scale with art) |
| Player slides down slopes while idle | `floor_stop_on_slope` off or friction not applied | Turn it on; decelerate to 0 when no input |
| Movement speed depends on frame rate | Moving in `_process` or forgetting `delta` in accel | Move in `_physics_process`; `move_and_slide` handles velocity * delta itself |
| Snags on tile seams | Rectangle corners hitting adjacent tile edges | Capsule or rounded shape; TileMapLayer physics merges cells in 4.5+ |
| Falls through one-way platforms at speed | Thin shape, large per-tick fall distance | Raise `one_way_collision_margin`, cap `max_fall_speed`, or raise physics ticks |
| Drop-through doesn't work on tiles | Tile physics layer not on the one-way layer bit | Put one-way tiles in their own TileMapLayer/physics layer on layer 3 |
| `velocity` multiplied by delta twice | `velocity * delta` passed somewhere | `move_and_slide()` already uses delta; keep `velocity` in px/s |

## Done when

- [ ] Movement runs in `_physics_process`, uses `velocity` + `move_and_slide()` and named input actions.
- [ ] Jump height and timing come from exported design values; coyote time and jump buffer are in.
- [ ] Walking up and down slopes keeps ground contact; idle on a slope does not slide.
- [ ] One-way platforms can be jumped through from below and dropped through with down + jump (if used).
- [ ] Tested with keyboard and gamepad; diagonal top-down speed equals straight speed.
