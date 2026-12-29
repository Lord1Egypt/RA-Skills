---
name: diluted-eps-treasury-stock
display_name: "库存股法稀释每股收益复算"
version: "1.0.0"
description: "Recalculate diluted EPS from time-weighted option lots and compare an optional reported value."
description_zh: "按库存股法逐批复算加权增股及稀释每股收益，可核对已报值。"
---
# 库存股法稀释每股收益复算

适用于正利润期间的期权批次复算与报表核对。仅供辅助复算，不构成最终审计意见。
不验证基础数据、适用准则、其他潜在普通股或利润调整。单位统一为元、股、天。

## 使用示例

在仓库根目录运行，Python 3.10+，仅用标准库。将下方 JSON 保存为 input.json。

```bash
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
```

```json
{
  "common_profit": "1200000",
  "basic_weighted_shares": 1000000,
  "average_price": 20,
  "period_days": 360,
  "lots": [
    {"id": "A", "count": 200000, "strike": 10, "active_days": 180},
    {"id": "B", "count": 80000, "strike": 20, "active_days": 360},
    {"id": "C", "count": 50000, "strike": 25, "active_days": 90}
  ],
  "reported_diluted_eps": "1.142857"
}
```

A 的行权款为 2000000 元，按均价可回购 100000 股，半年加权后增股 50000 股。
B、C 排除。稀释加权股数为 1050000，基本每股收益为 1.2，稀释每股收益为 1.142857，核对一致，退出 0。
内置演示将已报值改为 1.2，触发 CRITICAL。

--demo 与 --input 路径必须二选一。--format 可选 json（默认）或 md。
正常退出 0。启用 --strict-exit 且存在 CRITICAL 时退出 2，仍输出报告。
参数或输入错误退出 1，错误写入标准错误流。-h 或 --help 查看帮助。

## 输入与边界

UTF-8 JSON 对象，拒绝重复键和额外字段。仅 reported_diluted_eps 可省略。
数值可用 JSON 数字或普通十进制字符串，整数部分 1 至 40 位，可带 1 至 18 位小数。
拒绝数值字符串中的空白、前导加号、指数写法（包括 JSON 数字）、非有限数和布尔值。
字段名和字符串值均不允许 C0、DEL 或 C1 控制字符。负零按零处理，整数允许全零小数部分。

|字段|规则|
|---|---|
|common_profit|归属普通股的利润，须大于零|
|basic_weighted_shares|基本加权股数，须大于零，可有小数|
|average_price|期间均价 P，须大于零|
|period_days|期间天数 T，正整数|
|lots|批次数组，可为空|
|lots[].id|非空且唯一，区分大小写，限 Unicode 字母、数字、下划线、点、短横线|
|lots[].count|数量 N，正整数|
|lots[].strike|行权价 K，非负|
|lots[].active_days|有效天数 d，整数，0 ≤ d ≤ T，排除批次也校验|
|reported_diluted_eps|已报稀释每股收益，非负|

|条件|处理|
|---|---|
|K < P|行权款为 N × K，加权增股为 (N − 行权款 / P) × d / T|
|K = P 或 K > P|排除，行权款和加权增股均列零，不触发告警|
|d = 0 或 d = T|分别按零权重或全期权重计入|
|没有计入批次|稀释每股收益等于基本每股收益|

基本加权股数加上未舍入的加权增股合计得到稀释加权股数。利润分别除以两种股数得到基本与稀释每股收益。
Decimal 计算，加权增股、稀释加权股数及复算收益展示时按 ROUND_HALF_UP 保留至多六位小数。
核对精度为拟议 / PENDING_POLICY_PARAM。已报与复算收益分别舍入到六位后不等才触发冲突。
展示值可能因舍入为零或与展示明细之和有差异。

## 报告输出

Markdown 批次表使用行内代码原样显示批次 id，保留 `__x__` 等标识中的下划线。JSON 中的 id 保持原值。

### JSON 字段

- title、policy、disclaimer 为标题、拟议口径标记和辅助工具声明字符串。
- common_profit、basic_weighted_shares、average_price、period_days、reported_diluted_eps 回显输入，缺省已报值为 null，跳过核对。
- lots 按原顺序返回 id、count、strike、active_days，另含 included（布尔值，K < P 时为真）、proceeds（行权款）、weighted_increment（批次加权增股）。
- weighted_increment、diluted_weighted_shares、basic_eps、diluted_eps 分别为加权增股合计、稀释加权股数、基本与稀释每股收益。
- 所有数值均为普通十进制字符串，去除小数末尾的零。alerts 为数组，无冲突时为空，有冲突时含一个对象，字段为 level（CRITICAL）、code（EPS_CONFLICT）、message（中文说明）。

## 资源索引

- engine.py 提供命令行、复算逻辑和内置演示。
- test_engine.py 在同一进程内覆盖边界、输入校验、文档示例与命令行。测试输入仅在内存中构造，不创建临时目录或文件。
