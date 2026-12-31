---
displayName: 元器件选型替代与低功耗预算核对
name: hw-part-selection
version: 1.0.1
allowed-tools: Read, Bash, Glob, Grep, Write
description: Checks component substitutes by package, pin-to-function mapping (catches BJT C/E pin swaps), unit-converted directional parameters, stock and lifecycle, material change warnings, plus procurement-batch traceability and consistency checks (lotId/dateCode span, dielectric mix, material and copper-roughness spread) with a four-dimension comparison report, and duty-cycle current and battery lifetime budgets including static resistor pull-up/divider branches.
examples_en:
  - Can I directly swap these two SOT-23 transistors with the same package
  - The part I want has zero stock - how do I verify a substitute
  - With 18 uA sleep current and a 2.2M ohm pull-up, will my battery last 3 years
license: MIT-0
---



# 元器件选型替代与低功耗预算核对

选型替代里最容易出大事故的不是「参数差一点」，而是三类「看起来一样」：
1. **同封装≠同脚序映射**：SOT-23 三极管 1/2/3 脚号一样，但不同厂家的 2、3 脚 C/E 定义可能对调；真实案例里按数字脚序替换导致 200 套整批报废。
2. **参数写了数值没带单位/方向**：把 mA 和 µA 混看、把「越大越好」的耐压和「越小越好」的饱和压降方向搞反、缺参数默认打勾。
3. **只算 MCU 睡眠电流、忘了电路静态电流**：2.2 MΩ 上拉电阻在 3 V 下白白流掉 1.36 µA，叠加 18.26 µA 睡眠底电流虽只多 7.5%，但若产品指标按 3 年 1000 mAh 电池（七折可用 700 mAh）设计，允许平均电流上限其实只有 **26.62 µA**，稍微多唤醒几次就穿帮。

## 快速开始

先跑离线自测（退出码 0 表示脚本正常）：

```bash
python scripts/part_select.py --selftest
```

替代料比对（`cand_ok` 返回 0，`cand_pin_swap` 因脚序对调返回 1）：

```bash
python scripts/part_select.py compare --ref examples/ref_transistor.json --cand examples/cand_ok.json
python scripts/part_select.py compare --ref examples/ref_transistor.json --cand examples/cand_pin_swap.json
```

多候选一次对比并给出进入打样验证的推荐顺序（只要至少一个未被 reject 就返回 0）：

```bash
python scripts/part_select.py compare --ref examples/ref_transistor.json --cand examples/cand_pin_swap.json examples/cand_ok.json
```

低功耗电流与续航预算（达标返回 0，超预算返回 1）：

```bash
python scripts/part_select.py budget-current --profile examples/budget_e6_pullup.json
python scripts/part_select.py budget-current --profile examples/budget_wakeup_overrun.json
```

## 参数与脚序的输入格式

参考料和候选料都用同一个 JSON 结构（完整字段规范与单位表见 `references/part-selection-schema.md`）：

- 基本字段：`mpn`、`package`（如 `SOT-23`）、`lifecycle`（`active`/`nrnd`/`eol`）、`stock`（整数或 `null`）、`material`（可选材质描述）、`material_change`（可选布尔）。
- `pin_map`：键是**数字脚号字符串**，值是**功能字母/名称**（如 `{"1": "B", "2": "E", "3": "C"}` 或 `{"1": "G", "2": "D", "3": "S"}`）。
  若值里填的还是 `"1"` 这类数字，脚本只报未判定提示（`manualChecks`/`unverified`），因为**数字脚序相同证明不了功能脚序相同**。
- `params`：`{"参数名": {"value": 数值, "unit": "单位", "direction": "min 或 max"}}`。
  - `direction: "min"` = 候选值不得低于参考值（如耐压 VCEO、最大电流 IC）。
  - `direction: "max"` = 候选值不得高于参考值（如饱和压降 VCE(sat)、漏电流 ICBO、静态电流 Iq）。
  - 单位自动换算（V↔mV↔kV、A↔mA↔µA↔nA、ohm↔kohm、Hz↔MHz、mm↔µm 等），参考值用 `V`、候选用 `mV` 可以正常比。
  - 候选侧 `direction` 可以不写（以参考要求的 `direction` 为准），候选缺 `value`、单位不认识或量纲不同，一律标未判定。

## 结论桶与退出码（compare）

| `selectionStatus` | 含义 | 单候选退出码 |
|---|---|---|
| `reject` | 有阻断 ERROR：封装不同、`P-PIN-FUNC-MAP` 脚功能不同、参数不达标、库存 ≤0、生命周期停产等 | 1 |
| `conditional_sample_review` | 无阻断 ERROR，但存在参数未判定、库存/生命周期未提供或有材质切换 WARN | 0 |
| `candidate_for_sample_test` | 提供的核对项全过且无 WARN（仍需打样实测与 datasheet 视角核对，见 `manualChecks`） | 0 |

**严禁把 `conditional_sample_review` 或 `candidate_for_sample_test` 汇报成「可以直接量产替换」**：脚本只核对你填进 JSON 的数据，数据不全或填错脚本无从知道。

## 续航预算怎么算（budget-current）

- 工作状态：`states` 给每项 `current_uA` 和 `duration_s`，按周期时长加权求平均：`I_state_avg = Σ(I_i * t_i) / Σ(t_i)`。
- 静态电阻支路：`branches` 给 `voltage_v`、`resistance_ohm` 与可选 `duty`（默认 1.0 表示 24 小时持续通电），电流按欧姆定律 `I = V / R` 计算并折成 µA。
- 总平均电流 = 状态加权平均 + 电阻支路平均（字段 `resistiveBranchesAverageCurrent_uA` 与 `branchShareOfTotalPct` 让你一眼看到上拉/分压吃掉了多少电流预算）。
- 电池寿命：给 `battery_mAh`、`years`、`derating`（电池自放电/低温/老化综合折扣，0~1 之间）后，输出目标寿命允许的最大平均电流 `maxAllowedAvgCurrent_uA` 和预计可用年数 `estimatedLifeYears`；超预算 `meetsLifeBudget=false` 且命令退出码返回 1。
- 实测算例：1000 mAh 电池七折为 700 mAh，3 年按 `3×365.25×24 = 26298` 小时算，允许均值 `700000 µAh / 26298 h = 26.62 µA`：
  - 纯睡眠 18.26 µA + 2.2 MΩ 上拉 1.36 µA ≈ **19.62 µA**，预计约 **4.07 年** → 达标；
  - `budget_wakeup_overrun` 样例为睡眠 18.26 µA（9.9 s）+ 每 10 秒以 50 mA 射频收发 0.1 秒：加权均值达 **518.08 µA**（加上拉约 519.44 µA），远超 26.62 µA 上限，预计寿命仅约 **0.15 年**（不到两个月），脚本判超预算并返回退出码 1。

## 常见问题

- **Q：你支持哪些单位？比如 mV/V 和 µA/mA 混着写能认吗？**
  A：支持 V/mV/kV、A/mA/µA/uA/nA（自动把希腊字母 µ/μ 归一为 u）、Ω/ohm/kΩ/kohm（兆欧或毫欧请换算成数值配 `ohm`，防 MΩ/mΩ 大小写歧义）、Hz/kHz/MHz/GHz、W/mW/kW/µW、mm/µm/nm/cm、s/ms/µs/ns、F/µF/nF/pF、°C/% 等；不在表里的单位会安全地落入未判定，不会乱猜。完整列表见 `references/part-selection-schema.md`。
- **Q：B（三极管基极）和 G（MOS 栅极）都是 1 脚，脚本会判它们相等吗？**
  A：会判字符串不相等并报 `P-PIN-FUNC-MAP`，这是正确行为——BJT 与 MOSFET 驱动原理完全不同，本来就不能按引脚位置直接互换。若你的 `pin_map` 想表达位置映射，必须给真实功能名。
- **Q：候选参数比参考好，脚本会不会因为比值太大报错？**
  A：不会。min 方向只要候选 ≥ 参考就 PASS，max 方向只要候选 ≤ 参考就 PASS；但注意某些参数不是单调的（如 LDO 的 PSRR 和静态电流往往随负载变化，电容的直流偏压特性与容量标称值不是一回事），这类场景脚本只做标称数值核对，曲线特性要人工核对 datasheet 图。
- **Q：能直接联网帮我查立创/得捷库存吗？**
  A：不能，本脚本刻意保持离线纯标准库。你可以先把分销商网页上看到的库存、生命周期填进 JSON 再跑核对。

## Gotchas（踩坑实录）

- **坑：心算 3 年电池允许电流时把小时数少乘一个 10。** 700 mAh 摊 3 年是 26.62 µA 不是 266 µA（差 10 倍结论就反了）。
  **绕法**：测试专门锁死 `maxAllowedAvgCurrent_uA ≈ 26.62` 并同时测「纯睡眠达标」与「叠加唤醒超预算」两组正反例，不靠心算。
- **坑：C/E 脚序对调的三极管因为耐压、Vce(sat) 参数全达标就被放行。** 实测 `paramResults` 全 PASS 但 `pin_map` 错了，板子焊上去 200 套全废。
  **绕法**：`compare` 把脚序检查放在独立维度，参数全 PASS 也照样因 `P-PIN-FUNC-MAP` 判 `reject`。
- **坑：把顶/底视确认这种通用提醒塞进 `unverified`，导致完美匹配的替代料永远拿不到干净结论。**
  **绕法**：脚本已把通用人工提醒放进独立的 `manualChecks` 数组，`unverified` 只保留真实缺失的规格数据。

## 能力边界

- **明确不做**：不替代原厂 datasheet 逐字核对与实物验证，不做完整热仿真或电磁场仿真；不联网实时拉取分销商库存与价格，只核对你提供的 stock 数值；把批次字段一致性核对当作 IQC 实物检验替代；在未给日期码/粗糙度阈值时擅自判定批次合格或不合格。
- **已知限制**：参数余量比对依赖输入 JSON 中的单位、min/max 与 pin_map 数据准确性；pin_map 未给齐时不能确认字母键控封装（如 SOT-23 三极管）脚序等价；日期码仅按 YYWW 四位格式解析周跨度，跨 50/53 周年历差异未做天文级日历换算；批次一致性依赖输入 lotId/dateCode/dielectric/粗糙度字段真实性，未做实物标签核验。
- **证据强度**：单位换算（拒绝 mΩ/MΩ 混淆）、脚序冲突与低功耗静态支路预算经本地测试 [实测]；选型最终结论须人工对照原厂手册，未经第三方审核，不宣称已审核；批次一致性核对与四维报告生成新增 4 项测试 [实测]；除原厂文档外未经第三方审核，不宣称已审核。

## 深化扩展（2026-12-29 源码增补，未升版本）：批次一致性核对与四维对比报告

- **`scripts/batch_and_report.py`**（纯标准库离线，复用 `part_select.compare_parts`）：
  - `batch --spec <json> [--out <json>]`：核对采购/装配批次 `items` 的 `lotId`/`dateCode` 追溯（缺字段入 `unverified`；`YYWW` 周数非 1–53 报 `BATCH-DATECODE-INVALID` ERROR）、介质材质混料（`dielectric` 不一致报 `BATCH-DIELECTRIC-MIX`）、`material` 工艺材质差异、铜箔粗糙度 `copperRoughnessUm` 差异百分比。日期码周跨度只有在用户显式给 `rules.maxDateCodeSpanWeeks` 时才判超限（`BATCH-DATECODE-SPREAD-OVER-LIMIT`），不给阈值只报跨度事实并列 `unverified`，不内置未证实阈值。写出后 A1 回读。
  - `report --ref <json> --cand <json> [--cand ...] [--batch <json>] [--out <md>]`：生成「1. 参数对比 / 2. 封装对比 / 3. 脚序（功能脚序映射）对比 / 4. 工艺、物料与库存对比」四固定小节 Markdown 报告，并单列 `unverified`/`manualChecks` 与批次一致性结果（不给 `--batch` 时明示批次未核），结尾固定非量产放行声明。写 `--out` 后自动回读核对四个小节标题。

在本技能目录执行的复核命令（均返回 0）：

```bash
python scripts/batch_and_report.py batch --spec examples/batch_clean.json
python scripts/batch_and_report.py report --ref examples/ref_transistor.json --cand examples/cand_ok.json --batch examples/batch_clean.json
```

**`batch` 退出码纪律（P0-1）**：默认退出码 `0` 只表示「无 ERROR」，不表示无 WARN/未判定项——禁止只凭 rc=0 判整批通过，须读 `summary.warnings` 与 `summary.unverifiedItems`；CI/放行门禁加 `--strict`，此时 `errors>0` 或 `warnings>0` 或 `unverifiedItems>0` 任一成立均返回退出码 `1`。

