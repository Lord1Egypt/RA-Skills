---
displayName: 常见电机类型计算
name: motor-type-calc
description: Basic parameter conversion and sizing for PMSM, BLDC, brushed and stepper motors, each with its own control paradigm and formulas.
version: 1.0.1
license: MIT-0
examples_en:
- "Brushed motor speed at 12V and 2A load"
- "Step angle and speed of a 50-tooth stepper"
- "Induction motor sync speed and slip at 4-pole 50Hz"
---



# 常见电机类型计算

补的是"agent 声称覆盖三类电机但工具只有 PMSM 口径"的缺口。这三类是**不同控制范式**，所以不硬塞进 FOC 工具——单独成技能，做基础参数换算与选型校核。

## 30 秒上手

```bash
# 有刷：12V, Ia=2A, R=1Ω, Ke=0.01V/rpm → 1000rpm

python scripts/motor_types.py --calc brushed-speed --v 12 --ia 2 --r 1 --ke 0.01
python scripts/motor_types.py --calc brushed-stall --v 12 --r 1 --kt 0.01

# 步进：50齿×4 → 1.8°/200步；1000Hz → 300rpm；半保持转矩 → 0.6°误差
python scripts/motor_types.py --calc step-angle
python scripts/motor_types.py --calc stepper-speed --pulse-hz 1000
python scripts/motor_types.py --calc step-error --load-torque 0.25 --holding-torque 0.5
python scripts/motor_types.py --calc step-current --v 5 --r 2.8   # ULN2003 Vce≈1V

# 感应：4极50Hz → 1500rpm；1450 实际 → 3.33% 滑差；V/f 25Hz/400V → 200V
python scripts/motor_types.py --calc ind-sync-speed --f 50 --poles 4
python scripts/motor_types.py --calc ind-slip --f 50 --poles 4 --actual-rpm 1450
python scripts/motor_types.py --calc ind-vf --f 25 --f-rated 50 --v-rated 400
python scripts/motor_types.py --calc ind-torque --power-kw 4 --rpm 1440
```

## 公式与权威算例

| 类型 | 公式 | 公开算例 | 来源 |
|---|---|---|---|
| 有刷转速 | `N=(V-IaR)/Ke` | 12V/2A/1Ω/0.01 → 1000rpm | ROHM 电源设计 R 课堂 |
| 有刷堵转 | `I_stall=V/R`，`T_stall=Kt·V/R` | 12V/1Ω → 12A | Laurent Lessard ME4555 Eq.4 |
| 步距角 | `θ=360/(Nr×Nph)` | 50×4 → 1.8°，200 步/圈 | control.education / Next.gr |
| 步进转速 | `rpm=f×60/步数` | 1000Hz/200步 → 300rpm | 步进电机计算公式 |
| 位置误差 | `arcsin(TL/Th)/Nr` | 半保持转矩 → 0.6° | control.education |
| 相电流 | `I=(V-Vce)/R` | 5V/1V/2.8Ω → 1.43A | Next.gr ULN2003 |
| 同步转速 | `n_s=120f/P` | 4极50Hz → 1500rpm | mechcodex / Wikiwand |
| 滑差 | `s=(n_s-n)/n_s` | 1500/1450 → 3.33% | instrumentationblog |
| V/f | `V=Vr×min(f/fr,1)` | 25Hz/50Hz/400V → 200V | mechcodex |
| 转矩 | `T=9550P(kW)/rpm` | 4kW/1440 → 26.53Nm | mechcodex / PLC4Me |

## 三条防坑

1. **保持转矩只在零速有效**：步进速度上升按牵出转矩曲线下降；电感决定能达到多高转速——"更多电流买转矩，更多电压买速度"。
2. **负载 > 保持转矩 → FAIL 丢步**：工具类不给假的位置误差，直接判 FAIL（0.6° 是半保持转矩时的权威算例）。
3. **s=0 感应电机无转矩**：转子与旋转磁场无相对运动就没有感应电流——带载物理不可能；s<0 是发电工况。

## 边界

- 只做三类电机的**基础参数换算与选型校核**，不做 FOC 控制参数——PMSM/BLDC-FOC 用 `motor-pid-tuner`。
- 步进牵出转矩曲线、感应等效电路转矩式是简化模型，不给绝对精度承诺；V/f 低频需转矩提升补偿。
- 不推荐具体型号；驱动 MOS/过流阈值用 `motor-powerstage-design`，损耗结温用 `motor-thermal-design`。

## 复核命令

```bash
python -m pytest -q    # 12 passed
```

变异测试：同步转速 `120f/P` → `60f/P` → 1 项 FAIL（750 vs 1500），md5 还原。
