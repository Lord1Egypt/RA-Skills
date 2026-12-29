---
name: buyback-accretion
display_name: "回购融资每股增厚测算"
version: "1.0.0"
description: "Compare annual EPS before and after a debt-funded whole-share buyback and solve the neutral borrowing rate."
description_zh: "测算融资回购注销对每股收益的影响，识别全额注销和中性利率无唯一解的情景。"
---
# 回购融资每股增厚测算

适用于固定价格回购、比较多组借款方案与利率敏感性分析。仅作情景测算辅助工具，不构成最终审计结论或投资建议。未确认参数及阈值均为拟议 / PENDING_POLICY_PARAM。无内置商业门槛。

## 使用示例

从仓库根目录运行，Python 3.10+，仅用标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input scenario.json --format json --strict-exit
```

以下为 scenario.json 的完整内容。

```json
{
  "scenarios": [
    {
      "id": "A",
      "earnings": 1200000,
      "shares": 1000000,
      "repurchase_price": "20.00",
      "debt": 2000000,
      "interest_rate": "0.05",
      "tax_rate": "0.25"
    }
  ]
}
```

该例可购 100000 股，剩余 900000 股。税后利息 75000.00 元，融资后净利润 1125000.00 元。每股收益由 1.200000 增至 1.250000，变化 0.050000，中性年利率 0.080000，结果 ACCRETIVE，无预警，退出 0。

- `--demo` 与 `--input <path.json>` 必选其一。演示含正常、整股不足、全部注销三种情景。
- `--format json|md` 默认 md。`-h` 或 `--help` 显示帮助。
- 正常输出退出 0。加 `--strict-exit` 时有任一 CRITICAL 退出 2，只有 WARNING 或无提示仍退出 0。演示严格模式退出 2。
- 参数错误、文件不可读、输入无效均退出 1，错误写入标准错误流，整批不出报告。

## JSON 输入

UTF-8，可带 BOM。根对象仅含非空数组 scenarios，每项仅含下表全部字段。拒绝重复键。
数值接受普通十进制 JSON 数字或字符串，整数部分最多 30 位，小数部分最多 12 位。字符串使用 ASCII 数字，可有前导负号和小数部分。拒绝空白、控制字符、指数、布尔值及非有限数。负零归零。

|字段|含义与约束|
|---|---|
|id|批内唯一，区分大小写，1 至 64 个 ASCII 字母、数字、短横线或下划线|
|earnings|E，融资前年度净利润，元，可为亏损|
|shares|S，注销前股数，正整数，允许整数值小数|
|repurchase_price|P，每股回购价，元，正数|
|debt|D，新增借款本金，元，非负|
|interest_rate|r，非负借款年利率，小数制，0.05 表示 5%|
|tax_rate|t，有效税率，小数制，闭区间 [0,1]|

## 计算与边界

可购整股 Q = floor(D/P)，税后利息 I = D × r × (1 − t)。假定期初一次注销，全年按全部借款计息，余款无收益，税盾可充分利用。忽略手续费、其他股本变化、加权时间和稀释性工具。

|条件|处理|
|---|---|
|Q < S|基准 E/S，注销后 (E − I)/(S − Q)，变化为后者减前者|
|E × Q − I × S 大于、等于、小于 0|分别为 ACCRETIVE 增厚、NEUTRAL 持平、DILUTIVE 摊薄。方向本身不触发预警|
|0 < D < P|WARNING / NO_WHOLE_SHARE，仍扣息。D = P 可购一股|
|Q = S 或 Q > S|CRITICAL / FULL_RETIREMENT，保留购买力、利息、融资后利润和基准，剩余股数、注销后每股收益、变化、方向及中性利率均为 null|
|D × (1 − t) = 0|CRITICAL / ZERO_NEUTRAL_DENOMINATOR，中性年利率为 null，其他可算指标保留|

有效注销且分母非零时，中性年利率 = E × Q / [S × D × (1 − t)]。负解或超过 1 的解照实显示，负解在非负借款利率下不可达。方向按未舍入数值判定。

## JSON 输出

根对象含 policy（拟议 / PENDING_POLICY_PARAM）、disclaimer（辅助工具声明）、results（按输入顺序的数组）。每项字段如下。数值以定点字符串输出，按 ROUND_HALF_UP 舍入，无法计算时按上表返回 null。

|字段|含义|
|---|---|
|id|原情景标识|
|affordable_shares, remaining_shares|可购整股、剩余股数，整数串|
|after_tax_interest, post_earnings|税后利息、融资后年度净利润，元，2 位小数|
|baseline_eps, post_eps, eps_change|基准、注销后每股收益、每股变化，元/股，6 位小数|
|comparison|方向代码，见边界表|
|neutral_interest_rate|中性年利率，小数制，6 位小数|
|alerts|数组，每项含 level、code、message（中文说明），无提示时为空数组|

## 资源索引

- `engine.py` 提供 CLI、内置演示及中文报告。
- `test_engine.py` 校验计算、输入、文档示例和进程退出码。
