---
name: asian-average-lock
display_name: "算术均价期权锁定区间"
version: "1.0.0"
description: "Compute weighted arithmetic Asian call payoff bounds and classify guaranteed payment."
description_zh: "汇总已定价加权和，按剩余定价上下界测算看涨期权支付区间，判断正支付是否锁定。"
---
# 算术均价期权锁定区间

适用于部分定价、尚未定价或已全部定价的算术均价看涨期权复核。参数与风险分级均为**拟议 / PENDING_POLICY_PARAM**。
仅为辅助测算工具，不构成最终审计结论或投资建议。锁定结论仅在输入边界成立时有效。

## 使用示例

在仓库根目录使用 Python 3.10+。将以下 JSON 存为 `case.json`。

```json
{
  "fixed": [{"id": "F1", "price": "102.5", "weight": 2}],
  "remaining": [{"id": "R1", "lower": 98, "upper": 104, "weight": 1}],
  "strike": 100,
  "units": "12.5"
}
```

```bash
python -X utf8 scripts/engine.py --input case.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

文件示例的已定价加权和为 205，总权重为 3，均价为 101 至 103，总支付为 12.5 至 37.5，分级 OK，退出 0。
内置演示最高均价为 100，等于行权价，分级 CRITICAL。以上两条演示命令分别退出 2 和 0。

- `--demo` 和 `--input <path.json>` 必选其一。文件使用 UTF-8，可带 BOM。
- `--format json|md` 默认 md。`-h` 或 `--help` 查看帮助。
- 有效输入默认退出 0。指定 `--strict-exit` 时仅 CRITICAL 退出 2。输入或参数错误向标准错误流输出错误并退出 1。

## 输入约定

各层对象均须提供下表全部字段，拒绝多余字段和重复键。

|位置|字段|约束|
|---|---|---|
|根对象|fixed、remaining|数组，任一可空，合计 1 至 10000 条|
|根对象|strike、units|非负行权价、正份数，允许小数|
|fixed 每项|id、price、weight|标识、非负已定价格、正权重|
|remaining 每项|id、lower、upper、weight|标识、非负下界和上界、正权重，允许上下界相等|

id 为全局唯一、区分大小写的非空字符串，禁止首尾空白、C0、DEL、C1、行分隔符、段分隔符及孤立代理码。
数值可用 JSON 数字或普通十进制字符串，整数部分 1 至 30 位，可有 1 至 18 位小数，仅用 ASCII 数字。
负零归零，禁止正号、空白、布尔值、非有限值和科学计数法。数组顺序无关，不接收时间戳。

## 计算与分级

已定价加权和 F = Σ(price × weight)，总权重 W 含两组记录。分别将所有剩余定价取各自下界和上界。
每个端点的均价 A = (F + Σ(剩余价格 × weight)) / W，每份内在价值为 max(A − strike, 0)，总支付为每份内在价值乘以 units。
以未舍入的最低均价 L、最高均价 H 和行权价 K 比较。

|条件|status|level|
|---|---|---|
|L > K|GUARANTEED_POSITIVE|OK|
|L ≤ K < H|CONDITIONAL|WARNING|
|H ≤ K|GUARANTEED_ZERO|CRITICAL|

## 输出约定

JSON 根对象包含以下字段。所有数值均为普通十进制字符串，去除小数末尾的零。

|字段|内容|
|---|---|
|skill_id|固定为 `475_asian_average_lock`|
|policy、disclaimer|拟议标记、辅助工具声明|
|strike、units、total_weight、fixed_contribution|原始行权价、份数、总权重、已定价加权和，均保留精确值|
|lower、upper|两个端点对象，各含 average（均价）、intrinsic（每份内在价值）、payoff（总支付）|
|status、level、message|分类、风险级别、中文说明|

端点各值从未舍入结果独立按 ROUND_HALF_UP 保留至多两位小数。极小正值可能显示为 0。Markdown 提供中文摘要和端点表。
假定价格单位一致，端点允许同时达到。工具不验证行情、合同或路径约束，不计权利金、费用或折现，不估计概率或净利润。

## 资源索引

- `engine.py` 提供输入校验、区间计算及双格式报告。
- `test_engine.py` 提供边界、异常输入、文档示例及命令行测试。
