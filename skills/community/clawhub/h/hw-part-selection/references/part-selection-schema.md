# 替代料 JSON Schema、单位表与低功耗预算口径分册

## 目录

- [§1 替代料 JSON 字段完整说明](#1-替代料-json-字段完整说明)
- [§2 参数方向与单位换算表](#2-参数方向与单位换算表)
- [§3 规则 ID 汇总与判级依据](#3-规则-id-汇总与判级依据)
- [§4 低功耗预算计算口径与易漏项](#4-低功耗预算计算口径与易漏项)

## §1 替代料 JSON 字段完整说明

最小示例（一个 SOT-23 NPN 三极管）：

```json
{
  "mpn": "EXAMPLE-2N2222",
  "package": "SOT-23",
  "lifecycle": "active",
  "stock": 12000,
  "pin_map": {"1": "B", "2": "E", "3": "C"},
  "params": {
    "vceo": {"value": 40, "unit": "V", "direction": "min"},
    "ic": {"value": 600, "unit": "mA", "direction": "min"},
    "vcesat": {"value": 0.3, "unit": "V", "direction": "max"}
  }
}
```

字段细节：

- `package`：比对时忽略大小写与标点/空格差异（`SOT-23` 与 `sot 23` 视为相同，但 `SOT-23` 与 `SOT-23-3` 不同——多出的 `3` 会让归一化结果不等，避免把脚数不同的封装误判成一致）。若参考料写 `SOT-23`、候选写 `SOT-23-3`，请先人工确认二者是否指同一封装再统一写法，不要靠删字符绕过。
- `pin_map`：键可以是整数或数字字符串，JSON 序列化后统一按字符串处理。比对逻辑：
  - 参考料有某脚号、候选料没有该脚号（或反之）→ 报 `P-PIN-SET-DIFF` ERROR（注意含 EP 散热焊盘的封装要把 EP 脚也列进去，如 `"9": "EP_GND"`）。
  - 共同脚号上功能名不同（忽略大小写与首尾空白）→ 报 `P-PIN-FUNC-MAP` ERROR。
  - 任一共同脚号的功能值是纯数字（如 `"2"`）→ 视为未提供有效功能映射，进 `unverified` 提示。
  - 通用提醒（核对 datasheet 顶视/底视图方向）输出在 `manualChecks`，不影响 `unverifiedItems` 计数。
- `stock`：整数。`<= 0` 判 `P-STOCK-ZERO` ERROR；`1..99` 判 `P-STOCK-LOW` WARN；`null` 或缺失判未判定。数据请从分销商实时查询页或采购系统读取后填入（标注查询日期是好习惯，可加 `stock_checked_at` 备注字段，脚本会忽略未知额外字段）。
- `lifecycle`：识别 `active`、`nrnd`/`not_recommended`（WARN）、`eol`/`obsolete`/`discontinued`（ERROR）；空值或 `unknown` 按未判定处理。

## §2 参数方向与单位换算表

| 物理量纲 dimension | 支持的单位写法（不区分大小写） | 归一换算系数（乘到基准单位） |
|---|---|---|
| 电压 V | `V`, `mV`, `kV` | 1, 0.001, 1000 |
| 电流 A | `A`, `mA`, `uA`/`µA`/`μA`, `nA` | 1, 0.001, 1e-6, 1e-9 |
| 功率 W | `W`, `mW`, `kW`, `uW`/`µW` | 1, 0.001, 1000, 1e-6 |
| 电阻 ohm | `ohm`, `Ω`/`ω`, `kohm`/`kΩ`, `uohm`/`µΩ` | 1, 1e3, 1e-6（兆欧和毫欧请换算成数值配 `ohm`） |
| 频率 Hz | `Hz`, `kHz`, `MHz`, `GHz` | 1, 1e3, 1e6, 1e9 |
| 长度 mm | `mm`, `um`/`µm`, `nm`, `cm` | 1, 0.001, 1e-6, 10（cm→mm 为 10） |
| 时间 s | `s`, `ms`, `us`/`µs`, `ns` | 1, 1e-3, 1e-6, 1e-9 |
| 电容 F | `F`, `uF`/`µF`, `nF`, `pF` | 1, 1e-6, 1e-9, 1e-12 |
| 温度 | `C`, `°C`, `degC` | 仅差值比较口径按标量直接比对（°C 与 K 的温差等价，绝对温度混填须人工核对） |
| 百分比 | `%`, `percent` | 1 |

> **电阻 MΩ/mΩ 防呆**：因为脚本把单位统一转小写，`MΩ`（兆欧）和 `mΩ`（毫欧）都会变成 `mohm`。脚本对 `mohm` 直接拒绝换算（报 `UNVERIFIED_UNIT` 未判定），
> 要求写成 `1000000` + `ohm`（或 `kohm` 写千欧值），杜绝把 2.2 MΩ 上拉和 2.2 mΩ 分流电阻混成同一量级（相差 10⁹ 倍）。

- 方向判定容差：`min` 允许候选值有相对 `1e-9` 的浮点舍入误差（`cv >= rv - abs(rv)*1e-9`），`max` 同理对称处理。
- 比值字段在 detail 中输出 `cv / rv`（仅作参考展示，PASS/FAIL 严格按方向符号判）。

## §3 规则 ID 汇总与判级依据

| 规则 ID | 级别 | 触发与处理 |
|---|---|---|
| `P-PKG-DIFF` | ERROR | 封装归一化字符串不同；须改 PCB 或提供 land pattern 兼容证明 |
| `P-PIN-SET-DIFF` | ERROR | 双方 pin_map 的引脚号集合不完全重合（含 EP 脚差异） |
| `P-PIN-FUNC-MAP` | ERROR | 同一数字脚号对应的字母/功能名不同（三极管 C/E 对调事故核心防线） |
| `P-PARAM-FAIL` | ERROR | 候选参数换算到基准单位后不满足参考方向要求 |
| `P-STOCK-ZERO` | ERROR | 候选料 `stock <= 0`（无现货；参考 INMP441 库存为零仍被 AI 推荐的场景） |
| `P-STOCK-LOW` | WARN | 现货 1–99 颗，需确认采购批量与批次一致性 |
| `P-LIFECYCLE-EOL` | ERROR | `eol`/`obsolete`/`discontinued`，新设计不得采用 |
| `P-LIFECYCLE-NRND` | WARN | `nrnd`/`not_recommended`，不推荐用于新设计 |
| `P-MATERIAL-BATCH` | WARN | 材质字段变化或 `material_change=true`：28 GHz 铜箔粗糙度物料切换实测插损差 31%，高频/射频必须实测插损与阻抗批次一致性 |

设计取舍说明：参数缺失/缺单位/缺方向/量纲不符**不生成 `P-PARAM-FAIL` ERROR**，而是记入 `paramResults` 为 `UNVERIFIED_*` 并把详情写进 `unverified`，使 `selectionStatus` 降为 `conditional_sample_review`。这样设计的好处是「未判定」与「实测不达标」两种状态分开统计，但两者都不会给你 `candidate_for_sample_test` 的干净结论。

## §4 低功耗预算计算口径与易漏项

### 公式汇总

- 周期长度：`T = Σ t_i`（各状态持续秒数之和）。
- 状态平均电流：`I_state_avg (µA) = Σ(I_i(µA) × t_i(s)) / T`。
- 电阻支路平均电流：`I_branch (µA) = V(V) / R(Ω) × 10^6 × duty`。
  - 纯阻性分压器（两颗电阻串联跨电源地）的持续总电流用总电阻 `R_total = R1 + R2` 计算（中间抽头电压若还给 MCU ADC 供电/漏电，须另算 MCU 引脚输入漏电流）。
  - 若电阻支路只在唤醒工作时才接上电源，用 `duty = t_on / T` 折算。
- 总平均电流：`I_total_avg = I_state_avg + I_branch_avg`。
- 续航计算（1 mAh = 1000 µAh）：
  - 有效容量：`Q_eff (µAh) = battery_mAh × 1000 × derating`。
  - 预计寿命年数：`life_years = Q_eff / (I_total_avg(µA) × 24 × 365.25)`。
  - 目标年数允许最大平均电流：`I_allow (µA) = Q_eff / (target_years × 24 × 365.25)`。

### 实测验证过的数字组合（来自本技能测试）

- 睡眠 18.26 µA、上拉 2.2 MΩ @ 3 V（1.3636 µA）、1000 mAh 电池七折、目标 3 年：
  总均值 `19.6236 µA`，允许上限 `26.618 µA` → **达标，预计 4.068 年**（约 4.07 年）。
- 若每 10 秒唤醒一次、每次以 5 mA（5000 µA）工作 0.1 秒，状态均值被拉高到 `68.0774 µA`，加上上拉 1.3636 µA 共 `69.441 µA`：
  超过 26.618 µA 上限，预计寿命降到约 **1.15 年** → `meetsLifeBudget=false`。
- 若唤醒电流是 50 mA（射频发射典型量级）持续 0.1 秒/10 秒，仅唤醒占空比贡献 `50 mA × 1% = 500 µA` 均值，叠加 20 µA 底电流就是约 520 µA，3 年 1000 mAh 小电池完全不可能撑住。这类「平均电流陷阱」在低功耗无线传感节点里极其常见。

### 人工必须再核的几项（脚本输出 unverified 已提示）

1. **LDO / DC-DC 静态电流 Iq**：规格书标的 MCU 深度睡眠 2 µA，若前端挂了一个静态电流 30 µA 的 LDO，整机睡觉电流就是 32 µA 起步。反过来，如果测试是用整机电流表实测的 18.26 µA，里面已经含了电源芯片 Iq，就**不要**再重复把 LDO Iq 加一遍。
2. **上拉/分压电阻的供电来源**：I2C 上拉电阻在 MCU 进 deep-sleep 但外设从机仍带电时持续漏电；若把 I2C 外设断电而 MCU IO 未置高阻（形成 IO 钳位二极管倒灌电流），电流往往比电阻分压本身更大。
3. **电池 derating 的取值依据**：0.7 是兼顾自放电、低温容量折损和寿命末期老化的常用工程粗估折扣，具体电池化学体系（锂亚硫酰氯 vs 锂锰扣式 vs 锂离子）应以原厂放电曲线和自放电规格为准。
