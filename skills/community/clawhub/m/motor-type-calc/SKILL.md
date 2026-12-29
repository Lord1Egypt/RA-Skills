---
displayName: 常见电机类型计算
name: motor-type-calc
description: Basic parameter conversion and sizing for PMSM, BLDC, brushed and stepper motors, each with its own control paradigm and formulas.
version: 1.0.2
license: MIT-0
allowed-tools: Read, Bash, Glob, Grep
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

## A7 输入来源契约（可选严格模式）

默认命令行裸数字用法不变；正式选型核算可用 `--input-spec`（JSON：参数名 → `{value, unit, source}`）传入带来源参数，`--strict-input` 开启后命令行任何裸数字参数直接拒绝（退出码 2，错误码 `E_INPUT_SOURCE`），结果 JSON 带 `inputsWithSource` 回显。另支持可选 `--risk-label` 开关：开启时在 JSON 输出附加 `riskLabel`（`Read-Only / Headless`），不带时输出 schema 完全不变。

```bash
python scripts/motor_types.py --calc step-angle --strict-input --input-spec examples/motor_type_inputs_step.json
```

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

## Gotchas（踩坑实录）

> 以下条目均来自本技能真实测试断言与既有规则行为，非推测；复现依据见对应测试文件。

- **失效**：算感应电机滑差时给同步转速与实测转速相等的值（滑差 s=0），当作正常运行点  
  **绕法**：s=0 无转矩、带载物理不可能，`induction_slip` 返回 `status: FAIL`；先确认是否空载近似或实测转速抄错。
- **失效**：步进负载超过保持转矩后，继续引用脚本输出的 `error_deg` 位置误差数值  
  **绕法**：过载丢步时 `stepper_position_error` 判 `FAIL` 且 `error_deg` 为 null；不能把未丢步线性公式套到丢步工况。
- **失效**：极数传奇数（如 `--poles 3`）算同步转速，得到非标准极对数结果还当正常输出  
  **绕法**：极数非偶数或非法参数会失败关闭（输出 `error` 退出码 1）；极对数 p = poles/2 须为正整数。

## 能力边界

- **明确不做**：不处理无刷永磁电机 KV/Kt/Ke 与惯量反射（归 motor-selection-calc），不整定 FOC 参数（归 motor-pid-tuner）；不做电机磁路有限元设计与变频器硬件拓扑选型。
- **已知限制**：步进静态位置误差与保持转矩按未丢步线性近似计算，负载超过保持转矩时判 FAIL 且不给位置误差数值；感应电机同步转速与滑差计算要求极数为偶数且转速小于同步转速（s=0 判 FAIL），V/f 按线性恒磁通近似未补偿低频定子压降。
- **证据强度**：有刷 T-N 特性、步进步距角/丢步判据、感应同步转速/滑差/V-f 公式与失败关闭分支经本地测试验证 [实测]；近似模型在深度饱和与极端温升下精度未经第三方审核，不宣称已审核。
