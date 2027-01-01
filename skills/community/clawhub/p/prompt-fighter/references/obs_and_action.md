# Prompt Fighter V2.1 — `obs` & `action` Contract Quick Reference

## 1. Action Dict Returned by `decide(obs)` (`60Hz`, `< 2ms`)
```python
{
    "move_x": 0.0,     # float -1.0 .. 1.0 (X floor: 72..1528)
    "move_y": 0.0,     # float -1.0 .. 1.0 (Y depth: 548..852)
    "jump": False,     # Jump / JUMP_CANCEL after launcher / Quick Rebound
    "light": False,    # light_1/2/3, crouch+light=low_sweep, air=light_air
    "heavy": False,    # near=heavy, far=ranged wave, vs air=anti_air, crouch+heavy=overhead_slash, guard+heavy=guard_counter
    "skill1": False,
    "skill2": False,
    "skill3": False,
    "guard": False,    # Hold guard (crouch=False stand guard; crouch=True crouch guard); frames 6..9 = Just Parry
    "ult": False,      # Costs 100 rage; SUPER_CANCEL on confirmed hit for -4f startup & +14% dmg
    "dash": False,     # roll_fwd / backstep / sidestep (JUST_EVADE grants +20% next hit & cancels recovery)
    "throw": False,    # 6f uni_throw (ground) or air_throw (z > 18); pierces guard & parry
    "crouch": False,   # Crouch state / crouch guard / low_sweep & overhead_slash modifier
    "cheat": "",       # "" | "overdrive" | "truck" | "fleet" (Zero-Backlash Public Ultimates)
}
```

## 2. Three Zero-Backlash Public Ultimates (`self["cheat_ready"]`)
Zero opponent energy backlash; each resets only its own counter on cast.
- `"overdrive"`: unlocked by defense/parry (`target 8`, `6` with `ult_catalyst`). `6.5s` buff: `1.38x` dmg, `1.28x` speed, `2.2s` super armor, `+45` guard & `1.75x` guard regen.
- `"truck"`: unlocked by combos/cancels/mixups/whiff-punishes (`target 6`, `4` with `ult_catalyst`). `0.85s` warning then `240` dmg guard-breaking truck (`dodge via Y-move or jump Z >= 82`).
- `"fleet"`: unlocked by evades/Y-dodges/anti-airs/cross-ups (`target 5`, `4` with `ult_catalyst`). 3 orbital strikes (`0.65s` warn, `125` dmg each).

## 3. Key `obs` Fields
- **Top-level**: `frame`, `time_left`, `round_num`, `bo3`, `rounds_won`, `round_over`, `match_over`, `hitstop_frames`, `arena`, `self`, `opponent`, `projectiles`, `hazards`.
- **`self` / `opponent`**:
  - Position & physics: `idx, id, x, y, z, vx, vy, vz, facing`
  - Vitals & meters: `hp, max_hp, hp_ratio, rage, guard_gauge, guard_max, public_ults, cheat_ready, overdrive_timer, shield_timer, passive_timer, negative_warning, negative_penalty`
  - State & frames: `state, state_frame, move_id, move_frame, hitstun_frames, parry_stun_frames, knockdown_frames, invuln_frames, super_armor, is_crouching, is_sprinting`
  - Windows & CDs: `parry_cooldown_frames, parry_riposte_window, recent_block_frames, evade_buff_timer, rebound_cd, dash_cd, dash_kind, air_special_used, cooldowns{heavy,skill1,skill2,skill3,light_air,dash}, skill2_chain_step, skill2_chain_window, combo_count`
  - Build: `build{unified_chassis, skills, traits, stats, moves, morphs, points_spent, budget}`
  - States: `"IDLE"|"WALK"|"CROUCH"|"JUMP"|"DASH"|"ATTACK"|"HITSTUN"|"LAUNCHED"|"KNOCKDOWN"|"REBOUND"|"GUARD"|"GUARD_BREAK"|"PARRY_STUN"|"GRABBED"|"KO"`.
- **`projectiles[]`**: `{id, owner, kind, morph, x, y, z, vx, vy, vz, radius_x, radius_y, priority, armed, damage}`
- **`hazards[]`**: `truck`, `fleet_strike`, `lava_patch`, `quake_pillar` (always check `owner != self["idx"]` and dodge!).
- **`arena`**: `effective_min_x, effective_max_x, min_y, max_y, overtime_active, covers[], beacons[], drops[], sponsor_hazards[]`.
