---
name: ma-circular-ownership
display_name: "交叉持股穿透估值测算"
version: "1.0.0"
description: "Solve two reciprocal equity valuations and reconcile outside interests using Decimal."
description_zh: "根据两方剔除互持后的独立权益价值和互持比例，测算含互持价值及外部权益并对账。"
---
# 交叉持股穿透估值测算

适用于两方直接互持的并购估值复核。仅为辅助测算工具，不构成最终审计结论或投资建议。
假设双方同一计量单位、同一估值时点、按持股比例分享权益。未考虑多层持股、控制权溢价或税费。

## 使用示例

在仓库根目录使用 Python 3.10+，仅需标准库。

```text
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

将以下 UTF-8 JSON 保存为 input.json，或使用 `--input -` 从标准输入读取。

```json
{"A":"900000","B":"800000","x":"0.1","y":"0.2"}
```

行列式为 0.98，两方含互持价值均为 1000000.00，外部权益分别为 800000.00 和 900000.00，
合计 1700000.00，对账一致，级别 OK。批量格式如下。

```json
{"cases":[{"id":"STRESS","A":900000,"B":800000,"x":0.999,"y":0.999}]}
```

该场景行列式为 0.001999，级别 CRITICAL。演示含 OK、WARN 和 CRITICAL 三种场景。

- `--demo` 与 `--input PATH` 必选其一。可用 `-h` 或 `--help` 查看帮助。
- `--format json|md` 默认为 json，md 输出中文报告。
- 成功返回 0。启用 `--strict-exit` 时任一 CRITICAL 返回 2，仍输出报告。
  参数、文件或任一场景无效时整批返回 1，错误写入标准错误流。

## 输入与规则

单个对象恰含 A、B、x、y，自动分配 id 为 BASE。批量对象仅含非空数组 cases，
每项另须 id，限 1 至 64 个 ASCII 字母、数字、下划线或连字符，区分大小写且唯一。禁止重复键。
数值可用 JSON 数字或普通十进制字符串，整数和小数部分各最多 100 位，
允许负零并归零。拒绝布尔值、指数、非有限数、空白、控制字符及百分号。

|输入或条件|处理|
|---|---|
|A、B ≥ 0|分别为剔除对方持股价值后的独立权益价值，负值无效|
|0 ≤ x、y ≤ 1|x 为 A 持 B，y 为 B 持 A，越界无效|
|d = 1 − xy = 0|奇异，拒绝计算|
|0 < d ≤ 0.01|CRITICAL|
|0.01 < d ≤ 0.05|WARN|
|d > 0.05|OK|
|精确对账不符|覆盖为 CRITICAL|

两个敏感性阈值均为**拟议 / PENDING_POLICY_PARAM**。行列式越小，分母对估值的放大作用越强。
阈值仅用于提示复核。单向全资允许求解。

## JSON 输出

顶层对象包含字符串 title、disclaimer、policy、critical_max、warn_max 和按输入顺序排列的数组 cases。
数值均为非指数十进制字符串。输入回显、比例与行列式保留精度并去除小数尾零。
金额结果仅在展示时按 ROUND_HALF_UP 保留两位。每项字段如下。

|字段|含义|
|---|---|
|id、A、B、x、y|场景标识与规范化输入|
|determinant|d|
|gross_A、gross_B|(A + xB)/d、(B + yA)/d|
|outside_share_A、outside_share_B|1 − y、1 − x|
|outside_A、outside_B|各方含互持价值乘本方外部持股比例|
|outside_total、standalone_total|未舍入外部权益之和、A + B|
|difference、reconciled|外部合计减独立合计、通分后差额是否为零（布尔值）|
|rounding_gap|已展示的两项外部权益相加再减展示的外部合计，尾差不触发告警|
|level|OK、WARN 或 CRITICAL|

## 资源索引

- `engine.py` 提供命令行、演示、Decimal 计算和报告。
- `test_engine.py` 覆盖边界、输入校验、文档示例和退出码。
