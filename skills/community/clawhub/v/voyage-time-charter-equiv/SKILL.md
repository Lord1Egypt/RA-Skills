---
name: voyage-time-charter-equiv
display_name: "船舶航次等价期租收益核算"
version: "1.0.0"
description: "Calculate voyage days, sea fuel costs and daily TCE against hire."
description_zh: "按航段核算海上耗油、航次净收益及等价期租日收益，比较日租。"
---
# 船舶航次等价期租收益核算

适用于航次报价复核、租船方案比选。仅作航次测算辅助工具，不构成最终审计结论或租船建议。
仅计算海上耗油。在港天数计入总时间，在港燃油等额外成本需自行计入其他费用，避免重复扣费。全程使用同一币种。

## 使用示例

在技能目录内使用 Python 3.10+。将下方 JSON 保存为 UTF-8 文件 voyage.json。

```json
{
  "legs": [
    {"id":"A", "nautical_miles":1440, "knots":12, "daily_burn":24},
    {"id":"B", "nautical_miles":720, "knots":10, "daily_burn":20}
  ],
  "port_days":2, "fuel_price":600, "fees":18000,
  "freight":250000, "commission_rate":"0.04", "daily_hire":11000
}
```

```bash
python -X utf8 engine.py --input voyage.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例海上 8 天，总计 10 天，耗油 180 吨，燃油费 108000，佣金 10000，净收益 114000，日收益 11400，每日差额 400，退出 0。
内置演示将日租改为 12000，每日差额 −600，严格模式退出 2。

`--demo` 和 `--input <path.json>` 必选其一。`--format` 可选 json 或 md，默认 md。
成功默认退出 0，添加 `--strict-exit` 后仅 CRITICAL 退出 2。输入或参数无效时错误写入标准错误，退出 1。`-h` 或 `--help` 查看帮助。

## 输入约定

根对象和航段对象的字段均必填，拒绝额外字段或重复键。数值为非负 JSON 数字或同格式字符串，整数部分最多 18 位，小数最多 6 位，零可带负号。拒绝前导多余零、空白、指数、非有限值及布尔值。

|根字段|含义|
|---|---|
|legs|按输入顺序排列的 1 至 100 个航段对象|
|port_days|全航次在港天数，可为零|
|fuel_price|每吨燃油单价|
|fees|其他费用合计|
|freight|运费总额|
|commission_rate|佣金比例，闭区间 [0,1]，0.04 表示 4%|
|daily_hire|比较基准日租|

每个航段包含唯一且区分大小写的字符串 id（1 至 64 个 Unicode 字母、数字、下划线或短横线）、正数 nautical_miles（海里）、正数 knots（节）和 daily_burn（吨/天）。

## 输出与判定

JSON 根对象返回以下字段。所有数值输出为无指数十进制字符串，去除末尾多余小数零，负零归零。
使用 Decimal，按 ROUND_HALF_UP 展示，输入回显及天数、吨数最多 6 位小数，计算金额最多 2 位小数。比较和汇总使用未舍入值，显示差额为零时仍以 alerts 为准。

|字段|类型与含义|
|---|---|
|skill_id, policy, disclaimer|字符串，分别为目录名、拟议规则标记、辅助工具声明|
|port_days, fuel_price, fees, freight, commission_rate, daily_hire|规范化输入值|
|legs|航段数组，每项回显 id、nautical_miles、knots、daily_burn，新增 sea_days（海里 ÷ 节 ÷ 24）和 fuel_tons（航段天数 × 日耗油量）|
|sea_days, total_days|海上天数之和、海上加在港天数，总天数必须为正|
|fuel_tons, fuel_cost|海上总耗油量、总耗油量 × 单价|
|commission, net_proceeds|运费 × 佣金比例、运费减燃油费减其他费用减佣金|
|tce, daily_gap|净收益 ÷ 总天数、等价期租日收益减日租|
|alerts|数组，每项含字符串 level、code 和中文 message|

日租基准及告警规则均为 **拟议 / PENDING_POLICY_PARAM**。

|日收益相对日租|level|code|严格退出码|
|---|---|---|---|
|低于|CRITICAL|BELOW_HIRE|2|
|等于|WARNING|AT_HIRE|0|
|高于|空数组|无|0|

## 资源索引

- `engine.py` 提供离线核算和中文 Markdown 报告。
- `test_engine.py` 包含边界、文档示例和命令行测试。
