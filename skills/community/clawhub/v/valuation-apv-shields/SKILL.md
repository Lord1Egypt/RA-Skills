---
name: valuation-apv-shields
display_name: "调整现值融资效应分解"
version: "1.0.0"
description: "Discount annual unlevered flows, usable shields and distress costs on separate curves and subtract upfront fees."
description_zh: "按三条年度利率曲线分解经营现值、可用税盾与困境成本，扣除期初发行费后计算调整现值。"
---
# 调整现值融资效应分解

适用于已有逐年无杠杆现金流、可用税盾和困境支出预测的方案复核。
仅作估值辅助工具，不能替代最终审计或投资决策。税盾可用性、预测和利率由使用者核实。
不推算税率、违约概率或终值。全部金额统一为元。

## 使用示例

在仓库根目录运行（Python 3.10+）。将下方 JSON 保存为 UTF-8 文件 `input.json`。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 和 `--input 路径` 必选其一。可选 `--format json|md`，默认 md。
输入或参数错误返回 1，诊断写入标准错误。有效输入返回 0，启用 `--strict-exit` 且出现
CRITICAL 时返回 2，仍输出完整报告。演示 APV 为 -8000.00，第一条命令返回 2。

```json
{
  "issue_fees": "20",
  "years": [
    {"year": 1, "unlevered_flow": 1100, "usable_shield": 105, "distress_cost": 54,
     "operating_rate": "0.10", "shield_rate": "0.05", "distress_rate": "0.08"},
    {"year": 2, "unlevered_flow": 1221, "usable_shield": "111.30", "distress_cost": "58.86",
     "operating_rate": "0.11", "shield_rate": "0.06", "distress_rate": "0.09"}
  ]
}
```

示例经营现值 2000.00，税盾现值 200.00，困境成本现值 100.00，融资净效应 80.00，
APV 为 2080.00，无预警，返回 0。

## JSON 输入与边界

示例中的字段全部必填，禁止重复键或额外字段。除对象及数组外均为普通十进制数字或数字字符串，
可带负号，整数部分 1 至 30 位 ASCII 数字，小数部分如有须为 1 至 12 位。
拒绝空白、控制字符、布尔值、非有限值和指数记法。负零按零处理。

|字段|有效范围及含义|
|---|---|
|issue_fees|第 0 年一次性发行费，≥ 0|
|years|按年排列的对象数组，技术容量 1 至 100 年|
|year|年度唯一编号，从 1 起逐年加 1，缺年、重复、乱序均拒绝|
|unlevered_flow|年末无杠杆经营净流量，可负、零或正|
|usable_shield、distress_cost|年末可用税盾、困境支出，分别 ≥ 0|
|operating_rate、shield_rate、distress_rate|对应三项的当年单期利率，必须 > -1，等于或低于 -1 均拒绝。0.05 表示 5%|

每项第 t 年现值为该项当年金额除以从第 1 年到第 t 年各年 (1 + 对应利率) 的连乘积。
融资净效应 = 税盾现值合计 − 困境成本现值合计 − 发行费。APV = 经营现值合计 + 融资净效应。
按未舍入值汇总和判断，输出金额独立按 ROUND_HALF_UP 保留两位，明细显示值相加可能有尾差。

以下提示阈值均为 **拟议 / PENDING_POLICY_PARAM**，按表中顺序匹配。

|条件|级别及代码|
|---|---|
|APV < 0|CRITICAL / NEGATIVE_APV|
|APV ≥ 0 且融资净效应 < 0|WARNING / NEGATIVE_FINANCING|
|APV ≥ 0 且融资净效应 ≥ 0|无提示|

## JSON 输出

- `title`、`policy`、`disclaimer` 为标题、拟议标记及辅助工具声明字符串。
- `years` 为逐年对象数组，各含整数 `year` 和金额字符串 `operating_pv`、`shield_pv`、`distress_pv`。
- 顶层同名三个现值字段分别为经营、税盾、困境成本合计。另含 `issue_fees`、`financing_effect`、`apv`，依次为发行费、融资净效应和调整现值，均为金额字符串。
- `alerts` 为空数组或含一个对象，字符串字段 `level`、`code`、`message` 分别为级别、代码和中文说明。

## 资源索引

- `engine.py` 计算、校验和报告入口
- `test_engine.py` 边界、示例和命令行回归测试
