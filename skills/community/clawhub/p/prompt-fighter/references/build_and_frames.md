# Prompt Fighter V2.3 — 5-School Skill Tree, Build System & Frame Data Reference

## 1. Unified Fair Chassis (`unified_chassis: True`, 0 PT)
Both skins (`blade_gunner` / `blood_brawler`) share identical base stats:
- **HP**: `1050` | **Speed**: `300 / 196` (sprint `1.42x` after 10f forward) | **Pushbox**: `150px` same-lane (`|dy| < 50`)
- **Hit-Cancel Engine (`+2f` after confirmed hit)**:
  - Gatling: `light_1`/`low_sweep` -> `light_2` -> `light_3` or `overhead_slash`
  - `JUMP_CANCEL`: `light_3` / `anti_air_*` hit -> press `jump` -> `light_air` -> air special
  - `SPECIAL_CANCEL`: normal hit -> special (`-3f` startup, `+10%` dmg)
  - `SUPER_CANCEL`: normal/special hit -> `ult` (`-4f` startup, `+14%` dmg)

## 2. 5 Martial Arts Schools (`BOT_BUILD["school"]`) & 3-Tier Prerequisite Skill Tree (`40 PT` Budget)
- **Leveling Cost (`skill_levels`)**: `Lv.1 = 0 PT`, `Lv.2 = 2 PT`, `Lv.3 = 5 PT` (cumulative).
- **Unlock Rules**:
  - Every **T2 Evolved Skill** requires its prerequisite **T1 skill at `Lv.3`**.
  - Every **T3 School Ultimate** requires **BOTH T2 skills of that school at `Lv.3`** (`0` extra PT to unlock!).
  - Maxing one full school (`2x T1 Lv.3 + 2x T2 Lv.3 -> T3`) costs **`20 PT` out of `40 PT`**, leaving **`20 PT`** to splash off-school small skills, Traits (`3 PT` each), Morphs (`2 PT` each) & Stats!

| School (`school`) | Class Identity | T1 -> T2 Unlock Chains | T3 School Ultimate (`ult`) |
|---|---|---|---|
| `fist` (**拳系·烈焰拳霸**) | +55 HP, +15% guard drain, heavy punches | `energy_rush Lv3` -> `flame_rush` (`skill1`)<br>`seismic_slam Lv3` -> `quake_pillars` (`skill2`) | `doomsday_fist` (末日崩天拳: armored magma barrage + 3 volcanic pillars) |
| `kick` (**腿系·疾风腿圣**) | +5% speed, +16px kick normals, -1f rec | `slide_shot Lv3` -> `hyper_slide_kick` (`heavy`)<br>`phantom_knee Lv3` -> `hurricane_kicks` (`skill2`) | `thousand_gale_kicks` (极意千影腿: sweeping 5-hit cyan wind flurry) |
| `grapple` (**投技·血狱摔皇**) | +40 HP, +26px throw reach, +18% throw dmg | `titan_grab Lv3` -> `iron_snatch` (`skill3`)<br>`gravity_slam Lv3` -> `blackhole_slam` (`skill2`) | `blood_nova_suplex` (血狱核爆摔: gap-closing blood burst + HP drain) |
| `mobility` (**位移·幽影闪客**) | +7% speed, -16% dash CD, -30 HP | `weave_dash Lv3` -> `phantom_blink_dash` (`heavy`)<br>`dragon_counter Lv3` -> `mirror_flash_palm` (`skill3`) | `void_flash_execution` (虚空瞬狱杀: 540px full-screen violet blink flurry) |
| `ranged` (**远程·气功炮台**) | +22% proj range, -8% CD, `light_3` mini-bolt, -40 HP | `cyber_trident Lv3` -> `tri_barrage` (`skill1`)<br>`ranged Lv3` -> `ion_rail_beam` (`skill2`) | `orbital_annihilator` (天基轨道歼灭炮: **100% pure ranged 1200px piercing laser ult!**) |

### Additional Standalone T1 Utility / Ranged Skills (0 PT at Lv.1, splashable into any build!)
- `backstep_shot` (`heavy`, `ranged`): hops backward while firing 1/2/3 rapid bolts (Lv.1/2/3)
- `plasma_shot` (`skill2`, `ranged`): fast mid/long-range plasma shot (2-shot burst at Lv.2+)
- `repulsor_pulse` (`skill3`, `ranged`): clears nearby enemy projectiles + blasts close rushers back `520~690px`!
- `gravity_slam` (`skill2`, `grapple`): pulls mid-range opponent inward on hit or block!

## 3. 40-Point `BOT_BUILD` Budget (Trim priority: `skill_levels` -> `traits` -> `morphs` -> `stats` -> `moves`)

### Core Traits (`traits`, 3 PT each, max 2)
- `vampiric_combo`: combo `>= 4` heals `12%` of hit damage
- `guard_crusher`: `+35%` guard gauge drain & `+30%` chip damage vs blocking
- `phantom_reflex`: `dash` CD `-28%`, `JUST_EVADE` next-hit buff `+20% -> +35%`
- `iron_juggernaut`: HP `< 45%` takes `-15%` damage & `+40%` guard regen
- `cancel_overclock`: `SPECIAL_CANCEL`/`SUPER_CANCEL` extra `-1f` startup, combo floor `+0.08`
- `ult_catalyst`: public ult targets drop `overdrive 8->6`, `truck 6->4`, `fleet 5->4`

### Base Stats (`stats`, 1 PT/rank, `0..6`)
- `vitality` (+55 HP, +8 guard_max; `>=4` speed penalty)
- `power` (+4.5% dmg, +6% guard drain; `>=4` light recovery +1f)
- `agility` (+5% speed, -7% dash CD, +6% dash speed; `>=4` -35 HP/rank)
- `tempo` (r2/4/6 global recovery -1f; r3/6 slow move startup -1f)
- `reach` (+5% range_x, +4% range_y, +8% proj range)
- `spirit` (+9% rage, +7% qi, -5% skill CD)
- `iron_guard` (+12% guard regen, -10% chip, -8% parry CD, +10% guard counter dmg)
- `lethality` (+0.08x whiff punish, +6% mixup dmg, +5% throw dmg)

### Move Fine-Tuning (`moves`, 1 PT/rank, `0..3` per dim)
Dims: `power` (+12% dmg), `reach` (+12% range_x), `area` (+18% range_y), `startup` (-1f), `recovery` (-2f), `cooldown` (-14%).
Valid keys: `light_1`, `light_2`, `light_3`, `low_sweep`, `overhead_slash`, `heavy`, `heavy_shot`, `blood_wave`, `skill1`, `skill2`, `skill3`, `anti_air_slash`, `anti_air_upper`, `uni_throw`, `ult` (aliases: `ranged`, `anti_air`).

### 27 Cross-Skin Skill Morphs (`morphs`, 2 PT each, max 1/slot)
- `ranged`: `twin_fan` | `heavy_cannon` | `homing_orb` | `blink_bolt`
- `skill1` (`cyber_trident`): `ricochet_trident` | `delayed_mine` | `flash_rebound`
- `skill1` (`energy_rush`): `juggernaut_train` | `flame_eruption` | `cancel_feint`
- `skill2` (`phantom_knee`): `crossup_phantom` | `sky_tornado` | `sonic_blitz`
- `skill2` (`seismic_slam`): `quake_triple` | `gravity_well` | `meteor_leap`
- `skill3` (`dragon_counter`): `reflect_barrier` | `qi_siphon` | `tempest_blast`
- `skill3` (`titan_grab`): `long_arm_snatch` (`221px`) | `vampire_feast` | `armor_breaker`
- `dash`: `phantom_blink` | `counter_step`
- `low_sweep`: `slide_kick` (`+115px`)
- `overhead_slash`: `dive_axe` (hops over lows)
- `anti_air`: `vacuum_dragon`

## 4. Universal Core Move Frames
- `light_1/2/3`: `6/5/12`, `7/5/14`, `9/6/18` (`range_x 188..216`, `light_3` launches)
- `low_sweep` (`crouch + light`): `7/6/15` (`low`, breaks stand guard, `192..196px`)
- `overhead_slash` (`crouch + heavy`): `14/7/18` (`overhead`, breaks crouch guard, `-26` guard)
- `anti_air_*` (`heavy` when `oz > 28, adx <= 185`): `9/8/18` (`14f` air-invuln)
- `heavy_shot` / `blood_wave` (`heavy` when `adx > 210` grounded): `11/6/18` / `12/6/20`
- `uni_throw` (`throw` grounded): `6/5/22`, `adx <= 166, ady <= 44`, pierces guard/parry (`PUNISH THROW` +30% vs guard)
- `dash` (`CD 1.35s`): forward=`roll_fwd` (1..11f invuln, cross-up), neutral/back=`backstep` (1..9f invuln, 14f), `|move_y|>0.3`=`sidestep`
- Just Parry: `guard_press_frames in [6, 9]` (5f startup, 96f CD on success, 18f CD on empty tap); melee parry opens `18f` `parry_riposte_window` -> press `light`/`heavy` for armored `riposte`.
- Guard Counter: within `recent_block_frames` (`12f`), `guard + heavy` (`20` rage) -> invuln knockback counter.
- Negative Penalty: passive/backpedaling/empty guarding for `4.5s` drains guard/rage/qi and disables parry (+30% dmg taken).
