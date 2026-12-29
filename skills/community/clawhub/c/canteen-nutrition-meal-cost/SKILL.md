---
name: canteen-nutrition-meal-cost
display_name: "学校/企事业食堂营养配餐宏微营养素达标率、带量食谱热能占比与人均餐标成本审计器"
version: "1.0.0"
description: "Audit weekly menu nutrients, ingredient costs, waste and allergen labels against proposed group targets."
description_zh: "按年龄组复核每人供餐营养、成本、盘余和过敏原漏标。"
---
# 使用示例

在仓库根目录运行。将下方合成样例保存为 menu.json，示例只演示一个供餐日的复合食品，数值不代表真实食品成分。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input menu.json --strict-exit
```

```json
{
  "age_group": "示例组单餐",
  "targets": {"kcal":400,"calcium_mg":100,"iron_mg":3,"zinc_mg":2,"vitamin_a_ug":80,"vitamin_c_mg":10,"sodium_mg":500,"added_sugar_g":5},
  "policy": {"foods_min":1},
  "foods": [
    {"id":"豆制品甲","source":"soy","yield_pct":100,"price_kg":70,"allergens":["大豆"],
     "per100":{"kcal":400,"protein_g":14,"fat_g":12,"carb_g":59,"calcium_mg":100,"iron_mg":3,"zinc_mg":2,"vitamin_a_ug":80,"vitamin_c_mg":10,"sodium_mg":500,"added_sugar_g":5}}
  ],
  "days":[{"day":1,"meals":[{"id":"午一","fee":10,"waste_g":10,"labels":["大豆"],"items":[{"food":"豆制品甲","gross_g":100}]}]}]
}
```

样例成本 7 元，成本率 70%，盘余估损 0.7 元，无预警。
--demo 与 --input 二选一。--format 可取 json（默认）或 md。
有效输入默认退出 0，--strict-exit 遇 CRITICAL 返回 2，仅 WARNING 仍为 0。输入或参数错误返回 1。

## 输入约定

UTF-8 JSON。字段与上例一致，只有 policy 及其各项可省，禁止重复键和额外字段。
数值字段接受普通十进制 JSON 数字或十进制字符串，整数部分最多 16 位、小数最多 8 位，非负且不超过 10^15。两种形式均禁用科学计数法，布尔值无效。
年龄组、食材 id、餐次 id、食材引用及过敏原名称（allergens 和 labels）均限 1 至 80 个 Unicode 码位，禁止首尾空白。以下字符出现在任意位置都会使输入无效，JSON 转义解码后同样检查。两种输出格式均返回 1，错误写入标准错误流，不生成报告。

- 控制符（Cc，含 C0、DEL 和 C1）、格式字符（Cf，如零宽空格 U+200B）、代理码（Cs）及行段分隔符（Zl、Zp）。
- 即使运行环境的 Unicode 数据库将 U+0890、U+0891 或 U+13439 至 U+1343F 视为未分配码位，也按格式字符拒绝。
- 组合字素连接符 U+034F 和变体选择符（U+180B 至 U+180D、U+180F、U+FE00 至 U+FE0F、U+E0100 至 U+E01EF）。
- 韩文填充符（U+115F、U+1160、U+3164、U+FFA0）和盲文空白符 U+2800。

数组非空，只有 allergens 与 labels 可为空，二者内部各自禁止重复。校验通过的标识和过敏原按完整字符串精确匹配，不删除字符或做 Unicode 规范化。其他组合附标可保留，工具不判定所有形似字。

- age_group 为年龄组及供餐范围。targets 由使用者提供同范围每日 DRI 分配目标，能量与五项微量目标须正，钠与添加糖为上限。单位见后缀，ug 为微克。
- foods 按唯一 id 登记。source 取 animal、soy 或 other。yield_pct 在 (0,100]，price_kg 为毛料元/kg。
- per100 为每百克可食部数据，能量最多 900 kcal，克数最多 100，其他单项最多 100000。三大营养素克数合计最多 100，添加糖不超过碳水。能量与三大营养素合计须同时为零或同时为正。
- days 的 day 是严格递增的 1 至 7 整数。meals 的 id 全周唯一，fee 为正数元/人，waste_g 为折回可食原料口径的每人盘余克数，不能超过可食量。
- items 的 food 引用食材 id，同餐不可重复。gross_g 为正数克/人。过敏原按 foods.allergens 并集与餐次 labels 对照。

## 判定规则

全部目标、上限和 policy 参数均为拟议 / PENDING_POLICY_PARAM。下表为默认值，区间是两元素数组，端点合格，百分数范围 0 至 100。三项供能区间须允许合计 100%。

|参数或指标|触发条件|等级|
|---|---|---|
|energy_min_pct 默认 90，须正|能量达标率低于下限|CRITICAL|
|protein_pct [12,15]、carb_pct [55,65]|供能比越界|WARNING|
|fat_pct [25,30]|低于下限 / 高于上限|WARNING / CRITICAL|
|sodium_mg、added_sugar_g|超过各自上限|CRITICAL|
|五项微量营养素|各自达标率低于 100%|WARNING|
|quality_min_pct 默认 50|动物与大豆蛋白合计占比低于下限或无蛋白|WARNING|
|foods_min 默认 25，正整数|全周实际使用的不同食材 id 数不足|WARNING|
|cost_pct [60,85]|每餐成本率低于下限或高于上限|CRITICAL|
|waste_max_pct 默认 10|每餐盘余率超过上限|WARNING|
|过敏原|任一漏标|CRITICAL|

可食克数为毛重乘出成率。营养供应量按可食克数乘 per100 各项除以 100 求和。
逐日和周均均判定，周均只计录入日。达标率为供应量除目标，供能比按蛋白、脂肪、碳水每克 4、9、4 kcal 除以所报总能量，周比例用周总量相除。
成本按毛重克数乘公斤价除以 1000 汇总，再除餐费求成本率。盘余率按盘余除可食量，假设均匀剩余估算损失。判定用未舍入值。

## 输出

JSON 顶层含 title、disclaimer、policy_status、age_group、targets、policy（补全默认值）、days、weekly_average、distinct_foods、alerts。
day 和 distinct_foods 为整数，其余计算数字以十进制字符串表示。JSON 的 policy、targets、cost、fee、edible_g、net_g、waste_g 保留精确值，其余数值及 Markdown 最多两位小数，ROUND_HALF_UP。无分母的占比为 null，Markdown 显示破折号。

- days[] 含 day、meals、nutrition。meals[] 含 id、edible_g、waste_g、net_g（可食减盘余）、waste_pct、waste_cost、fee、cost、cost_pct、missing（漏标名称数组）。
- nutrition 和 weekly_average 含 per100 同名各项、quality_g、quality_pct、protein_pct、fat_pct、carb_pct，以及 kcal 与五项微量字段各追加 _attainment_pct 的达标率。
- alerts[] 含 scope（餐次 id、供餐日、周均或全周）、level、code、message。Markdown 汇总餐次、营养和预警。年龄组、餐次 id、漏标名称和预警范围中的波浪号等 Markdown 特殊字符会转义，防止误显示为删除线。JSON 保留原文。
- Markdown 的餐次列与预警范围使用相同的显示规则。若原标识含不换行空格（U+00A0）或以英文双引号开头，先按 JSON 字符串加引号并转义，其中 U+00A0 显示为字面量 `\u00a0`。这样可与普通空格区分。
- 在餐次列与预警范围中，若显示文本以反斜杠结尾，最后一个反斜杠写作 `&#92;`，避免 GFM 将下一列并入餐次。单个普通空格（U+0020）保留原样，连续两个及以上的普通空格逐个写作 `&#160;`（不换行空格），避免渲染时折叠。精确匹配或回填标识时请用 JSON 原值。
- 漏标名称按 Unicode 码位顺序排列。Markdown 的漏标栏在无漏标时留空。单个名称不含顿号、英文双引号或反斜杠时直接做 Markdown 转义。其余情况逐项按 JSON 字符串加双引号并转义，再做 Markdown 转义，用顿号分隔。两项显示为 `"大豆"、"花生"`，含顿号的单项显示为 `"大豆、花生"`。

仅供配餐运营辅助核查，不构成最终审计结论或临床膳食建议。供应量不扣盘余。短周仍按全周种类目标检查。须自行复核成分表、食材别名、标签及目标适用性，工具不验证实测摄入或交叉接触。

## 资源索引

- engine.py 提供命令行和内置合成案例。
- test_engine.py 提供边界与命令行测试。
