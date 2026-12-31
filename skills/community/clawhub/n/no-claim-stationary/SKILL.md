---
name: no-claim-stationary
display_name: "无赔款优待等级稳态测算"
version: "1.0.0"
description: "Solve stationary tier probabilities and compare the long-run mean premium multiplier with the entry tier."
description_zh: "按赔款次数分布、等级转移表和保费系数测算稳态占比、长期平均系数及入口差异。"
---
# 无赔款优待等级稳态测算

适用于核对无赔款优待方案的长期等级分布、平均费率影响和入口差异。
所有模型参数和可选涨幅上限均为拟议 / PENDING_POLICY_PARAM。
仅供辅助测算，不构成最终审计、核保或定价结论。

## 使用示例

在仓库根目录运行，Python 3.10+，仅标准库。以下输入保存为 UTF-8 的 case.json。

```json
{
  "entry_tier": "A",
  "max_increase_pct": "10",
  "claims": [
    {"count": 0, "probability": 0.8},
    {"count": 1, "probability": "0.15"},
    {"count": 2, "probability": "0.05"}
  ],
  "tiers": [
    {"id": "A", "multiplier": 1, "destinations": ["A", "B", "B"]},
    {"id": "B", "multiplier": "1.5", "destinations": ["A", "B", "B"]}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

示例文件两行转移概率均为 0.8、0.2，稳态占比也为 0.8、0.2。
平均系数 1.1，差额 0.1，涨幅 10%，恰等上限，无预警，退出 0。
内置演示超过拟议上限，以上三条命令依次退出 0、2、0。

- `--demo` 与 `--input <path.json>` 必选其一。可用 `-h` 或 `--help` 查看帮助。
- `--format json|md` 默认 md。正常输出到标准输出。
- `--strict-exit` 使 CRITICAL 返回 2，其他有效报告返回 0。无效输入始终返回 1，错误写入标准错误。

## 输入约定

根对象及子对象均禁止多余字段、重复键。除涨幅上限外各字段必填。
数值可用 JSON 数字或同形字符串，普通十进制，整数部分最多 30 位，小数最多 18 位。
禁止科学计数、前导加号、多余前导零、空白、布尔和非有限值。负零按零处理。

|字段|类型与规则|
|---|---|
|entry_tier|字符串，须存在于 tiers|
|claims|数组，1 至 32 个对象，所有等级共用|
|claims[].count|非负整数，严格递增，允许跳号，未列次数概率为零|
|claims[].probability|数值，闭区间 [0,1]，合计须精确为 1|
|tiers|数组，1 至 32 个等级对象，顺序决定矩阵行列|
|tiers[].id|唯一字符串，1 至 48 个汉字（U+4E00 至 U+9FFF）、ASCII 字母、数字、下划线或短横线，区分大小写|
|tiers[].multiplier|严格为正的保费系数|
|tiers[].destinations|与 claims 等长的字符串数组，逐项给出已定义的目的等级，允许重复|
|max_increase_pct|可选非负数，单位为百分点数值，10 表示涨幅 10%，省略则不检查|

## 计算规则及边界

每行按目的等级累加概率得到 P。用归一化条件替换 P 转置减单位阵的最后一行方程，
以 Decimal 放大平衡方程后按列选取绝对值最大的主元，采用 Bareiss 消元与回代。
校验稳态向量 π 满足 πP = π、各项非负且合计为 1。
长期平均系数 M 为各等级系数按 π 加权之和，入口系数为 B，涨幅为 (M−B)×100/B。

|条件|处理|
|---|---|
|概率合计小于或大于 1、稳态不唯一|拒绝测算，退出 1|
|概率合计等于 1 且解唯一|输出稳态，允许暂态等级概率为零|
|涨幅低于或等于上限，或未设上限|alerts 为空|
|涨幅高于上限|CRITICAL，INCREASE_LIMIT|

阈值按未舍入值交叉相乘判断。输出数值均为普通十进制字符串，ROUND_HALF_UP
保留最多 18 位小数，去尾零。独立舍入后占比之和可能有微差。

## JSON 输出

|字段|类型与含义|
|---|---|
|title、policy、disclaimer|字符串，标题、拟议参数标记、辅助用途声明|
|entry_tier、entry_multiplier|入口标识及其系数|
|tier_order、multipliers、stationary|同序字符串数组，等级标识、系数、稳态概率|
|transition_matrix|字符串二维数组，行表示来源，列表示目的，均按 tier_order 排列|
|mean_multiplier、change、change_pct|M、带符号差额 M−B、带符号涨幅（%）|
|max_increase_pct|上限字符串，未设置时为 null|
|alerts|对象数组，每项含字符串 level、code、message，分别为级别、代码和中文说明|

假设各期赔款次数分布与转移规则固定，周期链的稳态可解释为长期时间平均，
不保证单期分布收敛。未模拟退保、基础保费变化或实际赔款金额。

## 资源索引

- `engine.py` 提供校验、稳态求解和双格式报告。
- `test_engine.py` 提供边界、输入校验和命令行回归测试。
