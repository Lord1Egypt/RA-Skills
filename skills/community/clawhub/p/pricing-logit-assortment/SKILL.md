---
name: pricing-logit-assortment
display_name: "商品组合选择份额优化"
version: "1.0.1"
description: "Enumerate shelf assortments under multinomial logit demand and maximize expected net profit."
description_zh: "枚举货位可行组合，估算外部选择造成的访问流失，比较扣除固定上架费后的利润。"
---
# 商品组合选择份额优化

适用于已具备商品效用、单位贡献毛利和同期上架费的选品复核。
仅供辅助测算，不构成最终审计或上架决策。货位、搜索及流失上限均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在技能目录运行，将下方 JSON 保存到自选路径（示例为 input.json）。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

必须二选一使用 `--demo` 或 `--input <path.json>`。可选 `--format json|md`，默认 md。
有效报告通常返回 0，启用 `--strict-exit` 后有 CRITICAL 返回 2。无效输入或参数返回 1，错误输出到 stderr。
演示选择 A、B，预计流失 400 超过 350，净利润 7420。

```json
{
  "visits": 100,
  "outside_utility": "0",
  "shelf_slots": 1,
  "search_cap": 3,
  "max_lost_visits": 50,
  "items": [
    {"id":"A","utility":0,"margin":"6.5","listing_cost":25},
    {"id":"B","utility":0,"margin":7,"listing_cost":60}
  ]
}
```

示例评估 3 个组合，选 A，份额与外部份额均为 0.5，流失 50，净利润 300，严格模式返回 0。

## JSON 输入

UTF-8 对象，允许 BOM。除注明可选外均必填，拒绝多余字段与重复键。
数值接受 JSON 数字或普通十进制字符串，可带负号，整数部分 1–24 位，若含小数则小数部分 1–12 位。
仅 ASCII 数字，不接受布尔、数值字符串内的空白或非有限数。JSON 数字和数值字符串均拒绝科学计数法（e、E）。
负零归零，整数允许全零小数部分。

|字段|约束|
|---|---|
|items|非空对象数组，每项恰含下面四个子字段|
|items[].id|非空字符串，区分大小写，唯一，无首尾空白。禁止 C0（U+0000–001F）、DEL 和 C1（U+007F–009F）、代理码点、行或段分隔符（U+2028、U+2029）|
|items[].utility、outside_utility|商品及外部效用，可负。为控制指数计算精度与开销，全体极差技术上限为 2000|
|items[].margin|每次选购贡献毛利，可负|
|items[].listing_cost|非负，同一期间一次性固定上架费|
|visits|非负整数，同期访问量|
|shelf_slots|非负整数，每件占一位，多余货位允许闲置|
|search_cap|正整数，允许评估的最大组合数|
|max_lost_visits|可选，非负预计流失量上限，省略则不检查|

## 算法与边界

枚举大小从 0 到 min(货位数, 商品数) 的全部子集。外部选项始终存在，毛利为零。
每个组合以含外部的最大效用 m 平移，权重 exp(u−m)，份额为权重除以权重和。
流失量为访问量乘外部份额。净利润为访问量乘各入选商品份额与毛利乘积之和，再减入选上架费之和。
比较利润和流失量时使用展示舍入前的值。初始 Decimal 精度 p 为 100 加效用极差整数部分，指数采用 Decimal.exp。
利润差、流失量与上限之差、加权均值与最近舍入中点之差的绝对值若不超过 10^(60−p)，则复核差值的符号。
复核时先消去正分母，利润比较用交叉相乘，按指数相加的规则展开乘积，合并相同指数的十进制系数。
系数全部抵消才判相等。其余情况若求和结果的符号仍受精度影响，则将精度翻倍重算，直至能区分正负。
各项展示值独立按 ROUND_HALF_UP 舍入，恰在中点时向远离零的方向舍入。净利润从未舍入的金额计算。
模型假设每次访问至多选一件，不估计效用或库存约束。

|比较|小于|等于|大于|
|---|---|---|---|
|组合总数与 search_cap|完整枚举|完整枚举|拒绝输入，不返回部分解|
|候选利润与当前最优|保留原解|取按 Unicode 码点升序排列后字典序较小的 ID 序列，前缀短者优先|替换|
|最优解流失量与已设上限|通过|通过|CRITICAL，仅提示，不重选|

空组合利润为 0，外部份额为 1。零货位只评估空组合。搜索耗时随组合数增长，需合理设置搜索上限。

以下两例均为访问量 1、货位 2、搜索上限 4、外部效用 0、上架费均为 0。括号内依次为效用和毛利。

- A（0，14）与 B（1，7）时，A 和 A+B 的净利润均为 7。选 A，流失量 0.5，若上限为 0.3 则触发 CRITICAL，严格模式返回 2。
- B（0，0.070）与 A（1，0.035）时，B 和 A+B 的净利润均为 0.035。按字典序选 A+B，净利润显示为 0.04，未设流失上限时严格模式返回 0。

## JSON 输出

|字段|类型及含义|
|---|---|
|title、policy、disclaimer|字符串，标题、拟议参数标识和辅助声明|
|visits、shelf_slots、search_cap、evaluated|整数，访问量、货位、搜索上限及实际评估数|
|max_lost_visits|十进制字符串或未设置时的 null|
|selected|按 ID 排序的数组，元素仅含 id 字符串与 share 份额字符串，空组合为 []|
|outside_share、lost_visits|外部份额、预计流失量，十进制字符串，与 share 均最多 12 位小数，份额舍入后之和可能略偏离 1|
|listing_cost、net_profit|固定费合计与预计净利润，十进制字符串，最多 2 位小数|
|alerts|无提示为 []，超限时含一个对象，level 为 CRITICAL，code 为 LOST_VISITS_EXCEEDED，message 为中文说明|

## 资源索引

- `engine.py` 提供计算、演示与中文报告。
- `test_engine.py` 提供标准库 unittest 回归测试。
