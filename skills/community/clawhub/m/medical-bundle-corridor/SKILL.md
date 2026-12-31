---
name: medical-bundle-corridor
display_name: "医疗打包支付风险走廊结算"
version: "1.0.0"
description: "Pool episode differences and apply a symmetric corridor, directional shares and caps."
description_zh: "按病例扣除排除额，汇总结余与超支，测算双向风险走廊调整额并检查收费冲突。"
---
# 医疗打包支付风险走廊结算

适用于同一结算期、同一币种和同一分成方案下的脱敏病例清单。
目标、中性带、分成及封顶均为拟议 / PENDING_POLICY_PARAM，需另行确认。
仅作辅助测算，不构成最终审核或支付依据。不判断医疗必要性、费用资格或合同效力。

## 使用示例

在仓库根目录运行，Python 3.10+，仅用标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

`--demo` 和 `--input <path.json>` 必选其一。可选 `--format json|md`，默认 json。
输入或参数错误向标准错误输出提示，退出 1。有效报告默认退出 0。
加 `--strict-exit` 时有 CRITICAL 退出 2，正常或仅警告退出 0。演示包含两类冲突。

以下为 input.json 内容。

```json
{
  "neutral_band": 500,
  "gain_share": "0.6",
  "loss_share": "0.4",
  "gain_cap": 800,
  "loss_cap": 1500,
  "episodes": [
    {"episode_id": "E-A", "target": 12000, "charges": [
      {"charge_id": "C-A", "allowed_cost": 9800, "excluded": 300},
      {"charge_id": "C-B", "allowed_cost": 600, "excluded": 100}
    ]},
    {"episode_id": "E-B", "target": 9000, "charges": [
      {"charge_id": "C-C", "allowed_cost": 9100, "excluded": 0}
    ]}
  ]
}
```

病例差额分别为 2000 和 -100 元。整池差额 1900 元，带外 1400 元，
分成后 840 元，封顶后调整额为 800.00 元，严格模式退出 0。

## 输入约定

UTF-8 JSON 对象，可带 BOM。示例各层字段均必填，不接受多余或重复键。
数值可用 JSON 数字或十进制字符串，整数部分 1 至 30 位，可带 1 至 8 位小数。
仅限非负值，负零归零。禁止布尔值、指数、非有限数、空白及正号。金额单位为元。

|层级|字段|含义|
|---|---|---|
|根|neutral_band|全池单侧免分摊金额|
|根|gain_share, loss_share|结余、超支各自的比例，范围 [0,1]|
|根|gain_cap, loss_cap|结余、超支各自的全池分摊金额上限|
|根|episodes|1 至 10000 个病例对象|
|病例|episode_id, target|唯一病例标识、目标额|
|病例|charges|1 至 10000 个收费对象|
|收费|charge_id, allowed_cost, excluded|全池收费标识、含排除额的允许费用、该笔排除额|

两种标识均为 1 至 64 字符的字符串，限基本汉字（U+4E00 至 U+9FFF）、
ASCII 字母、数字、下划线、短横线。区分大小写。病例标识重复属于无效输入。
收费重复仅按标识判断，无法识别换号重报。请勿输入真实身份信息。

## 规则与边界

每例净成本 = 允许费用合计 − 排除额合计。D = 所有病例的目标减净成本之和。
B 为 neutral_band。先抵消正负差额，全池只扣一次中性带。

|条件|处理|
|---|---|
|单笔排除额小于或等于允许费用|正常扣除，相等时该笔净额为零|
|单笔排除额大于允许费用|CRITICAL，EXCLUSION_ABOVE_COST|
|同例或跨例重复收费标识|每次再次出现报 CRITICAL，DUPLICATE_CHARGE|
|D 小于 -B|loss，调整额为 -min((-D-B) × loss_share, loss_cap)|
|-B ≤ D ≤ B|neutral，带外额、分摊额和调整额均为零|
|D 大于 B|gain，调整额为 min((D-B) × gain_share, gain_cap)|
|分摊额小于或等于上限|不截减，仅严格超过时 capped 为 true|

全程 Decimal，使用未舍入值判断方向和封顶。输出金额按 ROUND_HALF_UP 保留两位，
明细显示值之和可能与整池显示值存在尾差。正值表示奖励，负值表示扣减。

## JSON 输出

- policy 和 disclaimer 为拟议标签与辅助声明。parameters 原样列出根层五个数值参数，
  以去尾零的十进制字符串表示。以下金额均为两位小数字符串。
- episodes 按输入顺序列出 episode_id、target、allowed_cost（合计）、excluded（合计）、
  net_cost（净成本）、difference（目标减净成本）。
- pool 含 target、net_cost、difference 三项汇总金额，direction（gain、loss 或 neutral）、
  excess（带外绝对金额）、before_cap（封顶前分摊绝对金额）、capped（布尔值）、
  settlement（带符号的结算调整额）。
- alerts 为数组，每项含 level（CRITICAL）、code、episode_id、charge_id、message（中文说明）。
  无冲突时为空数组。有冲突时整池暂停，episodes 为空数组，pool 为 null。

## 资源索引

- `engine.py` 提供命令行、脱敏演示、JSON 与中文 Markdown 报告。
- `test_engine.py` 提供边界、冲突、文档示例与命令行回归测试。
