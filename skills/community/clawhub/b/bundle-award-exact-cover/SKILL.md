---
name: bundle-award-exact-cover
display_name: "组合包采购互斥约束与定标比价"
version: "1.0.0"
description: "Find the cheapest exact lot cover subject to bid exclusions and supplier lot caps."
description_zh: "按组合报价、互斥对和供应商标包数上限，求最低总价完整方案或提示无解。"
---
# 组合包采购互斥约束与定标比价

仅供采购比价辅助使用，不构成最终审计意见或定标决定。供应商上限和互斥规则均标为**拟议 / PENDING_POLICY_PARAM**，须按采购文件人工确认。

## 使用示例

在技能目录下执行，Python 3.10+，仅依赖标准库。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 和 `--input 路径` 必选其一。`--format` 可选 json（默认）或 md（中文报告）。可行返回 0，无解时仅在指定 `--strict-exit` 后返回 2，否则返回 0。输入或参数错误向标准错误流写入提示并返回 1。`-h` 或 `--help` 显示帮助。

`--demo` 用同一组报价演示两种情形。甲的上限为 2 个标包，A 已占满上限，不能再选甲的 C。

- 未设互斥对时，选 A 和乙的 B，最低总价为 9100.00 元。
- 增加 A 与 B 互斥后无解，触发 CRITICAL。因此第一条命令返回 2，第二条返回 0。中文演示报告依次展示可行和无解结果。

将以下内容保存为 UTF-8 的 input.json。第三条命令返回 OPTIMAL，selected_bid_ids 为 ["A","B"]，total_price 为 "90.01"。C 同价，D 与 B 互斥。

```json
{
  "required_lots": ["L2", "L1"],
  "bids": [
    {"id":"A","supplier":"甲","lots":["L1"],"price":"60.005"},
    {"id":"B","supplier":"乙","lots":["L2"],"price":30},
    {"id":"C","supplier":"甲","lots":["L1","L2"],"price":"90.01"},
    {"id":"D","supplier":"乙","lots":["L1"],"price":40}
  ],
  "supplier_caps": {"甲":2,"乙":"2.0"},
  "forbidden_pairs": [["D","B"]]
}
```

## JSON 输入

示例的根字段和每条报价字段均必填，拒绝额外字段和重复键。ID 为区分大小写的非空字符串，禁止首尾空白、C0、DEL、C1、行及段分隔符和孤立代理码点。

|字段|类型与规则|
|---|---|
|required_lots|非空且不重复的标包 ID 数组|
|bids|报价对象数组，可为空。id 为唯一报价 ID，supplier 为供应商 ID，lots 为必需标包的非空无重复子集数组，price 为整份报价金额（元）|
|supplier_caps|对象，已出现的供应商 ID 映射到非负整数标包上限。未列供应商不限，可用空对象|
|forbidden_pairs|数组，每项为两个不同且已存在的报价 ID 组成的数组。无方向，禁止重复，可用空数组|

数值接受普通十进制 JSON 数或字符串，字符串格式为 `-?[0-9]+(\.[0-9]+)?`，须非负。拒绝布尔、指数、非有限值。负零归零，整数上限允许全零小数部分。

## 判定规则与边界

按 Unicode 码点升序选择首个未覆盖标包，仅尝试包含它的整份报价。每份报价独立使用 Decimal 和 ROUND_HALF_UP 舍入到分，再累加。所有报价应采用相同计价口径。计算精度按报价位数和标包数扩展，局部最大指数设为 `decimal.MAX_EMAX`，可处理舍入或累加进位超过默认指数上限的金额。实际规模受 Python Decimal 实现和可用内存限制。

|条件|处理|
|---|---|
|与已选报价有重叠标包或形成互斥对|剪枝|
|该供应商累计标包数小于或等于上限|允许继续，等于时不可再增加|
|累计标包数大于上限|剪枝，零上限禁止该供应商中选|
|部分总价高于已有最优总价|剪枝，等价仍继续|
|各标包均恰好一次|取总价最低者，同价取升序报价 ID 列表中字典序最小者|
|无完整方案（含空报价数组）|仅此情况触发 CRITICAL|

## JSON 输出

`--input` 返回下表所列的单份报告。`--demo` 保留无解报告的全部顶层字段，另加 `feasible_example` 对象，内容为同一格式的可行报告。其 `status` 为 `OPTIMAL`，`selected_bid_ids` 为 `["A","B"]`，`total_price` 为 `"9100.00"`。顶层 `status` 为 `INFEASIBLE`，`total_price` 为 `null`。

|字段|内容|
|---|---|
|title、policy、disclaimer|技能标题、拟议标记、辅助工具声明，均为字符串|
|required_lots、supplier_caps|排序后的必需标包数组、输入上限对象（值为整数字符串）|
|status、total_price|OPTIMAL 和两位小数金额字符串，或 INFEASIBLE 和 null|
|selected_bid_ids、awards|升序中选报价 ID 数组及对应报价对象数组，字段同输入，lots 已排序，price 为两位小数字符串。无解时两者均为空数组|
|supplier_counts|中选供应商 ID 到累计标包数整数字符串的对象，无解为空对象|
|alerts|可行为空数组，无解含一项，level 为 CRITICAL，code 为 NO_EXACT_COVER，message 为中文说明|

最坏情况下搜索耗时呈指数增长，适用于可枚举规模。仅计算已录入的约束，不核验资质、报价真实性或规则效力。

## 资源索引

- `engine.py` 提供校验、精确覆盖搜索与报告。
- `test_engine.py` 提供标准库 unittest 测试。
- `SKILL.md` 提供输入约定与复核示例。
