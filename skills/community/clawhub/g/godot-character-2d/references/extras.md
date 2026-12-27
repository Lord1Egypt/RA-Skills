# Platformer extras: wall slide and jump, dash, moving platforms

All numbers are starting values. Add these to the `PlatformerPlayer` script from SKILL.md.

## Wall slide and wall jump

```gdscript
@export_group("Wall")
@export var wall_slide_speed: float = 60.0      # max fall speed while pressing into a wall
@export var wall_jump_push: float = 160.0       # horizontal speed away from the wall
@export var wall_jump_lock: float = 0.15        # s of reduced air control after a wall jump

var _wall_lock_left: float = 0.0

func _wall_logic(delta: float, dir: float) -> void:
	# Call after gravity and before move_and_slide().
	_wall_lock_left = maxf(_wall_lock_left - delta, 0.0)
	if is_on_floor() or not is_on_wall_only():
		return
	var normal: Vector2 = get_wall_normal()
	var pressing_into_wall: bool = dir != 0.0 and signf(dir) == -signf(normal.x)
	if pressing_into_wall and velocity.y > wall_slide_speed:
		velocity.y = wall_slide_speed
	if _buffer_left > 0.0:
		_buffer_left = 0.0
		velocity.y = _jump_velocity
		velocity.x = normal.x * wall_jump_push
		_wall_lock_left = wall_jump_lock
```

While `_wall_lock_left > 0`, use a small `air_accel` (or skip horizontal input) so the player cannot instantly
steer back into the wall. `is_on_wall_only()` and `get_wall_normal()` use the last `move_and_slide()` result.

## Dash

```gdscript
@export_group("Dash")
@export var dash_speed: float = 360.0
@export var dash_time: float = 0.14
@export var dash_cooldown: float = 0.4

var _dash_left: float = 0.0
var _dash_cooldown_left: float = 0.0
var _dash_dir: Vector2 = Vector2.RIGHT
var _can_air_dash: bool = true

func _try_dash() -> void:
	if not Input.is_action_just_pressed(&"dash") or _dash_cooldown_left > 0.0:
		return
	if not is_on_floor() and not _can_air_dash:
		return
	var input: Vector2 = Input.get_vector(&"move_left", &"move_right", &"move_up", &"move_down")
	_dash_dir = input.normalized() if input != Vector2.ZERO else Vector2(-1.0 if $AnimatedSprite2D.flip_h else 1.0, 0.0)
	_dash_left = dash_time
	_dash_cooldown_left = dash_cooldown
	_can_air_dash = is_on_floor()

func _physics_process(delta: float) -> void:
	_dash_cooldown_left = maxf(_dash_cooldown_left - delta, 0.0)
	if is_on_floor():
		_can_air_dash = true
	_try_dash()
	if _dash_left > 0.0:
		_dash_left -= delta
		velocity = _dash_dir * dash_speed      # ignore gravity and input during the dash
		move_and_slide()
		if _dash_left <= 0.0:
			velocity *= 0.5                    # keep some momentum
		return
	# ... normal movement from SKILL.md ...
```

Add the `dash` action to the Input Map first.

## Moving platforms

- Use `AnimatableBody2D` for platforms moved by code or an `AnimationPlayer`; keep `sync_to_physics = true`
  so riders get the platform's motion.
- Animate the platform in the physics step: AnimationPlayer `callback_mode_process = ANIMATION_CALLBACK_MODE_PROCESS_PHYSICS`.
- On the player, `platform_on_leave` decides what happens when jumping off:
  `PLATFORM_ON_LEAVE_ADD_VELOCITY` (default, carries momentum),
  `PLATFORM_ON_LEAVE_ADD_UPWARD_VELOCITY`, or `PLATFORM_ON_LEAVE_DO_NOTHING`.
- `platform_floor_layers` / `platform_wall_layers` restrict which layers count as moving platforms.

```gdscript
# platform.gd on an AnimatableBody2D, simple ping-pong
extends AnimatableBody2D

@export var offset: Vector2 = Vector2(96, 0)     # sample travel
@export var duration: float = 2.0

func _ready() -> void:
	var start: Vector2 = position
	var tween := create_tween().set_loops().set_process_mode(Tween.TWEEN_PROCESS_PHYSICS)
	tween.tween_property(self, "position", start + offset, duration).set_trans(Tween.TRANS_SINE)
	tween.tween_property(self, "position", start, duration).set_trans(Tween.TRANS_SINE)
```
