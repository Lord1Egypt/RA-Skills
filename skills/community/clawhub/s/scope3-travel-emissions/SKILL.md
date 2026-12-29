---
name: scope3-travel-emissions
display_name: "商旅间接排放与披露核对"
version: "1.0.0"
description: "Reconcile offline travel activity with dated emission factors and reported emissions."
description_zh: "统一客公里与入住间夜，按日期匹配排放因子，核对分类披露并量化缺口。"
---
# 商旅间接排放与披露核对

适用于商旅台账复算、因子覆盖检查和分类披露复核。仅为辅助工具，需专业复核，不构成最终审计意见。
全部规则、示例因子、上浮范围和容差均为拟议 / PENDING_POLICY_PARAM，无内置权威因子。

## 使用示例

在本目录使用 Python 3.10+。将下方 JSON 保存为 UTF-8 文件 input.json。

```text
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
```

--demo 与 --input 路径必选其一。--format 可选 json 或 md，默认 md。
输入或参数错误返回 1，错误写入 stderr，stdout 不输出报告。正常生成报告返回 0，启用 --strict-exit 时含 CRITICAL 返回 2，仅 WARNING 仍为 0。
演示包含航空差异、铁路缺因子和住宿一致。

```json
{
  "tolerance_kg": "0.5",
  "activities": [
    {"id":"A","category":"air","class":"经济舱","date":"2025-03-01","distance":500,"unit":"km","passengers":2,"uplift_pct":8},
    {"id":"B","category":"hotel","class":"standard","date":"2025-03-01","rooms":2,"nights":3}
  ],
  "factors": [
    {"id":"F","category":"air","class":"economy","start":"2025-01-01","end":"2025-12-31","unit":"kgCO2e/pkm","rate":"0.1"}
  ],
  "reported": [{"category":"air","kg":108},{"category":"hotel","kg":30}]
}
```

示例航空已核算 108 kgCO2e，住宿缺 6 间夜，状态 INCOMPLETE，严格模式返回 0。

## 输入约定

对象仅允许列出的必填字段，拒绝重复键。顶层含 tolerance_kg（各类别绝对容差，kgCO2e）及三个数组
activities、factors、reported，各至多 10000 项，仅 activities 必须非空。
数字为非负普通十进制数或数字串，整数部分 1 至 18 位，小数至多 12 位，负零归零。禁止布尔和非有限值。JSON 数字及数字串均禁止科学计数法（如 `1e2`、`"1E-2"`）。
id 在活动和因子中全局唯一，区分大小写，限 1 至 64 个 ASCII 字母、数字、下划线或短横线。日期均为 YYYY-MM-DD。

- activities 每项含 id、category、class、date。交通另须 distance（正数，每人实际总里程）、unit（km 或 mi）、passengers（正整数）、uplift_pct（百分数，0 表示不上浮）。住宿另须 rooms（实际入住房间数）、nights（每间晚数），均为正整数。
- factors 每项含 id、category、class、start、end、rate（单位活动量排放系数）、unit（交通 kgCO2e/pkm，住宿 kgCO2e/room_night）。日期闭区间允许同日起止，同类别同等级禁止重叠。
- reported 每项含 category、kg（kgCO2e），每类最多一项。按活动与披露类别的并集核对。

文本字段不能为空或全为空白。JSON 解码后，字段值的任何位置（含首尾）均禁止 C0（U+0000–U+001F，含制表符、回车和换行）、DEL（U+007F）、C1（U+0080–U+009F）、行分隔符 U+2028 和段分隔符 U+2029。即使使用 JSON 转义，任一违规也会使整份输入无效。

仅活动和因子的 `class` 在通过上述检查后去除首尾空白（Python `str.strip()`），再将英文转为小写匹配。内部空白不删除。示例中 `"\u3000eCoNoMy\u00a0"`（全角空格和不换行空格）匹配 `economy`，而 `"\teCoNoMy\t"` 和 `"eco\nnomy"` 均返回 1。类别与单位须按规定原样填写。

|category|class 代码及别名|
|---|---|
|air|economy 经济舱、business 商务舱、first 头等舱|
|rail|first 一等座、second 二等座|
|road|standard 标准|
|hotel|standard 标准|

## 规则与边界

客公里 pkm = 每人公里数 × 人数，1 mi = 1.609344 km。间夜 room_night = 房间数 × 晚数。
仅航空允许 0 至 100（含端点）的上浮，其余交通须填 0，住宿固定为 0。
排放 = 原始标准化活动量 × (1 + uplift_pct / 100) × rate。
按类别、标准等级、活动日期精确匹配。跨因子期间的住宿由输入方拆行，往返和上浮避免重复计入。
Decimal 精度 128，排放不提前舍入，缺失百分比按 ROUND_HALF_UP 舍入至两位小数。差额 = 已核算 − 披露。

|条件（分类按下列顺序判断）|状态及提示|
|---|---|
|缺披露行|UNREPORTED，CRITICAL|
|差额 > 容差，或因子齐全且差额 < 负容差|MISMATCH，CRITICAL|
|仍有缺因子活动|INCOMPLETE|
|其余，含差额绝对值等于或小于容差|OK|

每条缺因子活动独立产生 WARNING，代码 MISSING_FACTOR。已核算值仅是下限，不能据此确认一致。
仅披露的类别按活动量零核对。总差额仅供参考，不抵消分类告警。未核验台账完整性、因子来源或披露范围。

## Markdown 输出

报告含汇总、风险提示、分类核对和活动明细。明细中的活动和因子编号、缺因子警告中的活动编号均使用行内代码，保留可见的下划线。表中未知或不适用的值显示为 —，未知的合计差额显示为“未知”。

## JSON 输出

数值均为去除无意义尾零的普通十进制字符串。所有 kg 字段单位为 kgCO2e。编号原样保留，告警消息中的编号也不加 Markdown 标记。

- 顶层 title、policy、disclaimer、tolerance_kg、known_kg（已核算合计）、reported_kg（已披露合计）、delta_kg（合计差额，缺披露行时为 null）及以下数组。
- details 按输入顺序含 id、date、category、travel_class（标准代码）、quantity（上浮前活动量）、unit、uplift_pct、factor_id、rate、factor_unit（所需因子单位）、start、end、kg。缺因子时 factor_id、rate、start、end、kg 为 null。
- categories 按 air、rail、road、hotel 顺序含 category、unit、quantity、missing_quantity（缺因子活动量）、missing_pct（缺失量占本类活动量的百分比，分母为零时 null）、known_kg、reported_kg、delta_kg、status。缺披露时 reported_kg、delta_kg 为 null。
- alerts 每项含 level、code、category、message，严重告警代码同分类状态。空数组表示无告警。

## 资源索引

- engine.py 提供离线计算、演示与报告。
- test_engine.py 提供单元测试、命令行和示例回归测试。
