---
name: option-butterfly-convexity
display_name: "期权不等距蝶式凸性核验"
version: "1.0.0"
description: "Check all same-expiry call triples for positive quoted credits using minimum integral lots."
description_zh: "按对侧行权价差配置双翼，核验同到期看涨期权卖出中腿、买入双翼的净额。"
---
# 期权不等距蝶式凸性核验

用于复核同标的、同到期、同乘数、同一时点的看涨期权报价。仅供辅助核验，非最终审计结论或交易建议。
调用方负责确认标的、乘数、报价同步性与单位。未计费用、乘数、滑点、盘口深度及成交风险。

## 使用示例

从仓库根目录运行，Python 3.10+，仅标准库。将下方 JSON 保存为 UTF-8 文件 quotes.json。

```json
{
  "lot_step": 2,
  "calls": [
    {"id":"C","expiry":"2030-06-21","strike":110,"bid":"1.8","ask":2},
    {"id":"A","expiry":"2030-06-21","strike":95,"bid":10,"ask":11},
    {"id":"B","expiry":"2030-06-21","strike":100,"bid":"8.5","ask":9}
  ]
}
```

```bash
python -X utf8 scripts/engine.py --input quotes.json --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
```

示例按 A、B、C 排序，买 4 手、卖 6 手、买 2 手。中腿收入 51，双翼成本 48，净额 3，严格模式返回 2。
必选且仅选 `--demo` 或 `--input <path.json>`。可选 `--format json|md`（默认 json）、`--strict-exit`，帮助用 `-h` 或 `--help`。
成功默认返回 0，严格模式遇任一 CRITICAL 返回 2。参数或输入无效返回 1，错误写入标准错误。

## 输入约束

所有字段必填，拒绝未知字段和重复键。数值接受 JSON 数字或十进制字符串，整数部分 1 至 24 位，
可带小数点及 1 至 12 位小数。只接受 ASCII 数字，负零归零，拒绝空白、正号、指数、布尔值及非有限值。

|位置|字段|约束|
|---|---|---|
|根对象|lot_step|三腿共同手数步长，正整数，可写作 2.00|
|根对象|calls|3 至 50 个报价对象|
|报价|id|1 至 48 位 ASCII 字母、数字、下划线或连字符，区分大小写且唯一|
|报价|expiry|有效日期字符串 YYYY-MM-DD，所有报价一致|
|报价|strike|正行权价，数值唯一|
|报价|bid、ask|每手买价和卖价，0 ≤ bid ≤ ask，允许相等|

## 规则与边界

升序枚举全部三元组，含非相邻及等距组合。令左、右相邻价差为 L、R，双翼权重依次为 R/(L+R)、L/(L+R)。
用十进制余数求 L、R 的最大公因子 g。按 R/g、(L+R)/g、L/g 分别乘步长，得到最小买、卖、买手数。
净额为中腿 bid 乘卖出手数，减去两翼 ask 各乘买入手数之和。阈值标记为拟议 / PENDING_POLICY_PARAM。

|精确净额|级别|含义|
|---|---|---|
|小于 0|OK|净支出|
|等于 0|OK|收支相等|
|大于 0|CRITICAL|正净额，需复核|

## JSON 输出

根对象含 policy（阈值标记）、disclaimer（辅助说明）、expiry（到期日）、lot_step（步长）、
critical_count（CRITICAL 组数，JSON 整数）、triples（按行权价组合字典序排列的对象数组）。
除组数外，数值均为普通十进制字符串，去除小数末尾零。仅展示舍入使用 ROUND_HALF_UP。

|每组字段|含义|
|---|---|
|ids、strikes、lots|各含三项，低、中、高行权价顺序的编号、行权价、手数|
|weights|低、高两翼权重，分别舍入到小数点后 8 位，不参与手数计算|
|body_proceeds、wing_cost|精确中腿收入、双翼成本|
|net_exact、net_credit|精确净额、舍入至小数点后 2 位的净额|
|level|按 net_exact 判定的 OK 或 CRITICAL|

## 资源索引

- `engine.py` 提供离线 CLI 和脱敏演示。
- `test_engine.py` 覆盖计算、输入校验、文档样例与退出码。
