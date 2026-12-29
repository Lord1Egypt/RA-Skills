---
name: rebar-concrete-waste-audit
display_name: "建筑施工混凝土配合比、钢筋理论重量（0.00617·d²）与实耗损耗率偏差审计器"
version: "1.0.0"
description: "Offline QS checks for rebar ticket weight, concrete mix, material consumption and excess cost by floor."
description_zh: "按栋层核对钢筋磅单与领料、混凝土送方与配合比，统计超出损耗限额的成本。"
---
# 使用示例

Python 3.10+，仅需标准库。在技能目录运行，输入文件由使用者提供。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input audit.json --format json --strict-exit
python -X utf8 engine.py --input audit.json --format md --strict-exit
```

必选且互斥的来源为 `--demo` 或 `--input <path.json>`。可选 `--format json|md` 默认 json，
`--strict-exit` 使含 CRITICAL 的有效报告返回 2（演示即此情形）。其余有效报告返回 0。
参数或输入无效返回 1，错误写入标准错误。用 `-h` 或 `--help` 查看帮助。

以下 audit.json 返回 0，只有 WASTE 预警，合计 420.00 元。

```json
{
  "policy": {"short_pct": 5},
  "rebar": [
    {"id":"R1","building":"甲栋","floor":"F1","unit_price":"4.2",
     "diameter_mm":20,"total_length_m":1000,"ticket_kg":2468,
     "drawing_kg":2300,"issued_kg":2369}
  ],
  "concrete": [
    {"id":"C1","building":"甲栋","floor":"F1","unit_price":420,
     "drawing_m3":100,"delivered_m3":104,"water_kg_m3":160,
     "cement_kg_m3":320,"binder_kg_m3":360}
  ]
}
```

## 输入约定

UTF-8 JSON 对象，可带 BOM。只接受下列字段，禁止重复键。字段名及字符串值均禁止 C0（U+0000 至 U+001F）、DEL（U+007F）和 C1（U+0080 至 U+009F）控制字符，包括 JSON 转义解码后的控制字符。顶层 policy 为可选阈值对象，
rebar、concrete 各为可选数组，各最多 10000 行，合计至少一行。每行字段均必填。

- 公共字段 id、building、floor 为区分大小写的脱敏字符串，长度为 1 至 32 个字符，仅允许汉字（U+4E00 至 U+9FFF）、英文字母（A–Z、a–z）、数字（0–9）、下划线或短横线。id 在两表全局唯一。unit_price 为元/kg 或元/m³。
- rebar 每行对应一组同径材料。diameter_mm 为 6 至 40 的整数，total_length_m 为总长（m），ticket_kg 为磅单净重，drawing_kg 为图纸用量，issued_kg 为实际领用量（均为 kg）。
- concrete 每行对应同配比浇筑区段。drawing_m3 为图纸体积，delivered_m3 为累计送方（m³）。water_kg_m3、cement_kg_m3、binder_kg_m3 分别为每方水、水泥、胶凝材料总量（kg/m³）。胶凝材料包含水泥，少于水泥为输入错误。
- 数值接受普通十进制 JSON 数或数字字符串，整数部分 1 至 12 位，最多 6 位小数，仅用数字 0–9。两种形式均拒绝科学计数法（e 或 E）。拒绝布尔值、含空白的数字字符串和非有限数。负零按零处理。单价、用量、长度及配料均须为正。

## 阈值与边界

默认及覆盖值全部为**拟议 / PENDING_POLICY_PARAM**，使用前按项目约定核实。
policy 可逐项覆盖。百分数取 [0,100)，4 表示 4%。waste_pct 必须小于 severe_pct。

|字段|默认|触发条件|等级及代码|
|---|---:|---|---|
|short_pct|4|磅单偏差率 < 负容差|CRITICAL SHORT_WEIGHT|
|scrap_pct|3|领用损耗率 > 上限|WARNING SCRAP|
|waste_pct|3|送方损耗率 > 预警线且 ≤ 严重线|WARNING WASTE|
|severe_pct|5|送方损耗率 > 严重线|CRITICAL SEVERE_WASTE|
|under_pct|1|送方损耗率 < 负容差|CRITICAL UNDER_POUR|
|max_wc|0.5|水量 / 水泥量 > 上限，上限须在 (0,1]|CRITICAL HIGH_WC|
|min_binder|300|胶凝材料 kg/m³ < 下限，下限须为正|CRITICAL LOW_BINDER|

钢筋理论 kg = 0.00617 × 直径² × 总长。磅单偏差率 = (净重 − 理论重) / 理论重 × 100%。
损耗率 = (领用量或送方 − 对应图纸量) / 图纸量 × 100%。按原值比较，等于边界不越过该线。
每行超额 = max(0, 实耗 − 图纸量 × (1 + 对应 scrap_pct 或 waste_pct / 100))。
超额乘单价，按栋层及全表分别精确累加后四舍五入到分。短重和欠浇不计价，不冲抵其他记录。

## JSON 输出

- title、policy_status、disclaimer 为标题、阈值标记及免责声明。policy 返回上表七个生效值。
- rebar、concrete 均为数组，保留各自行的全部输入字段，另含 loss_pct（损耗率）、cost_exact（超耗元）。
  rebar 另含 theoretical_kg、deviation_pct（磅单偏差率）、excess_kg。concrete 另含 wc（水灰比）、excess_m3。
- alerts 为对象数组，每项含 id、level、code、message（记录标识、等级、上表代码、中文提示）。无异常为空数组。
- floors 每项含 building、floor 和 rebar_exact、concrete_exact、total_exact、total_yuan（两类成本、精确合计、到分合计，均为元）。totals 含相同四个金额字段。
- 所有数值输出为定点字符串。loss_pct、deviation_pct、wc 保留六位，total_yuan 保留两位，均采用 ROUND_HALF_UP。其余数值去除小数末尾多余零。

## 复核提示与 Markdown 输出

两种报告的 HIGH_WC 提示均列出未舍入的比较式（水量 > max_wc × 水泥量 = 允许水量）。
例如水量为 160.000001、水泥量为 320、max_wc 为 0.5 时，wc 显示为 `0.500000`，
提示中仍可看到 `160.000001 > 0.5 × 320 = 160（kg/m³）`。水量恰为 160 时不触发。

Markdown 列出免责声明、拟议阈值、复核事项、非空材料明细表、分层成本表及合计到分金额。
复核事项中的 id 及各表中的 id、building、floor 均用行内代码保留原文，区分 `__R1__` 和 `____R1____` 等标识。JSON 中保留原始标识。

## 适用限制

仅供工程量与成本辅助复核，不构成最终审计、质量鉴定或舞弊认定。
请先按同一核算范围汇总，避免重复分摊图纸量。领用可含库存，独立于本批到货。
送方仅作实浇代理量，需复核退料、现场签认及试验记录。无时间序列、变更计价或进度款审核功能。

## 资源索引

- `engine.py` 提供 CLI、演示数据及报告生成。
- `test_engine.py` 提供边界、输入及 CLI 回归测试。
- `SKILL.md` 提供输入示例、输出字段和审计口径。
