---
name: supplier-all-units-break
display_name: "采购全量折扣跨档补量核算"
version: "1.0.0"
description: "Compare pack-rounded orders under all-units prices and surplus holding costs."
description_zh: "按整包实际档位核算全量采购额和余量持有成本，比较补量节省额。"
---
# 采购全量折扣跨档补量核算

适用于单品整包采购、全量折扣比价及基准报价复核。档位及成本参数均为**拟议 / PENDING_POLICY_PARAM**。
仅作采购核算辅助工具，不构成最终审计结论或下单授权。

## 使用示例

在技能目录运行，使用 Python 3.10+ 标准库。下例另存为 UTF-8 的 `input.json`。

```json
{
  "required_units": 93,
  "pack_size": 10,
  "holding_cost": "0.5",
  "quoted_baseline_rate": 9,
  "tiers": [
    {"id": "A", "start": 1, "rate": 10},
    {"id": "B", "start": 98, "rate": 9},
    {"id": "C", "start": 111, "rate": 8},
    {"id": "D", "start": 119, "rate": 7}
  ]
}
```

```bash
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

示例基准 100 件命中 B，合计 903.50 元。补 20 件后命中 D，采购额 840.00 元，
余量 27 件，持有成本 13.50 元，合计 853.50 元，节省 50.00 元。仅有补量提示，退出 0。
演示将基准报价改为 10，与 B 档冲突，严格模式退出 2。

`--demo` 和 `--input <path.json>` 必选其一。`--format json|md` 默认为 md。
有效输入默认退出 0，加 `--strict-exit` 后有 CRITICAL 退出 2，其余仍为 0。
输入或参数错误向标准错误流输出错误信息，退出 1。

## 输入 JSON

顶层对象及档位对象均拒绝重复字段和未知字段。除标明可选外均必填。
数值用普通十进制 JSON 数或字符串，整数部分 1 至 30 位，小数部分如有为 1 至 12 位。
不接受指数、非有限数、布尔值、空白或正号。负零按零处理。

|字段|类型和含义|
|---|---|
|required_units|正整数，需求件数|
|pack_size|正整数，每包件数|
|holding_cost|非负数，每件余量在本期的持有成本，元|
|quoted_baseline_rate|可选非负数，整包基准量的外部报价，元/件，仅供核对|
|tiers|非空档位对象数组，按 start 严格递增|
|tiers[].id|唯一字符串，区分大小写，1 至 64 个 Unicode 字母数字、下划线或短横线|
|tiers[].start|正整数，含本档起点，单位为件|
|tiers[].rate|非负数，本档全量单价，元/件|

## 规则与边界

需求和各档起点分别向上取整至包倍数。候选取整包需求（基准）及所有不低于基准的整包起点，去重升序。
按订量命中的最大原始起点给全部件数计价，末档无上限。
总成本 = 订量 × 实际单价 +（订量 − 原始需求）× 持有单价。
档内成本斜率非负，因此仅需比较各档最小可行订量。按未舍入总成本、订量升序选优。

|条件|处理|
|---|---|
|基准小于首档起点|无覆盖，拒绝输入|
|订量小于、等于、大于下一起点|留在本档、进入下一档、按实际档位重查|
|单价或持有成本小于、等于、大于零|拒绝、允许、允许|
|报价与基准实际单价不等|CRITICAL / BASELINE_RATE_CONFLICT，仍按档位表试算|
|选中量大于基准|WARNING / EXTRA_PACKS，提示复核库存容量|
|选中量等于基准|无补量提示|

## 输出 JSON

所有数值均为十进制字符串。件数和单价去除无效尾零。金额和节省额各自按 ROUND_HALF_UP 舍入至两位，展示分项之和可能与合计相差一分。

|字段|含义|
|---|---|
|title、policy、disclaimer|标题、参数状态及辅助工具声明，均为字符串|
|required_units、pack_size、holding_cost、quoted_baseline_rate|输入回显，未提供报价时为 null|
|tiers|档位数组，每项含 id、start、rate 和整包起点 packed_start|
|candidates|候选数组，每项含订量 units、实际档位 tier_id、单价 rate、余量 surplus、采购额 purchase、持有成本 carrying、合计 total|
|baseline、chosen|基准、最优候选对象，字段同 candidates 元素|
|extra_units、savings|最优相对基准的新增件数、基准总成本减最优总成本（元）|
|alerts|提示数组，每项含字符串 level、code、message，无提示时为空数组|

不处理分段累进价格、运费跳变、库存上限和多品合并。报价冲突需人工复核。

## 资源索引

- `engine.py` 提供命令行、核算和中文报告。
- `test_engine.py` 提供 unittest 边界、示例及命令行验证。
