---
name: mining-haul-match-diesel
display_name: "矿山/采石场矿卡运距循环时间、铲车匹配系数（Match Factor）与吨矿油耗效率审计器"
version: "1.0.0"
description: "Audit fleet matching, payload bands and diesel intensity by haul route."
description_zh: "按线路复核矿卡与铲车匹配、称重载荷、吨公里油耗及柴油成本。"
---
# 矿山与采石场装运复核

适用于露天矿或采石场同一统计期内的调度复盘。仅为辅助工具，不构成最终审计或安全鉴定。
所有阈值及基准均为拟议 / PENDING_POLICY_PARAM，须结合设备与现场工况复核。
演示为合成数据。异常可能涉及怠速、故障、计量偏差或燃油流失，不能据此认定盗油。

## 使用示例

在技能目录运行。以下 JSON 可保存为 input.json。

```bash
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input input.json --format json --strict-exit
```

`--demo` 与 `--input 路径` 必选其一，路径为 `-` 时读取标准输入。
`--format md|json` 默认 md。正常返回 0，参数或输入无效返回 1。
加 `--strict-exit` 时有 CRITICAL 返回 2，仅 WARN 仍返回 0。演示含严重告警。

```json
{
  "price_per_l": "7.20",
  "routes": [{
    "route_id": "A",
    "num_trucks": 5,
    "num_shovels": 1,
    "minutes": {"spot": 1, "load": 4, "haul_loaded": 8, "queue_dump": 1, "dump": 1, "return_empty": 5},
    "rated_t": 100,
    "distance_km": 3,
    "baseline_l_per_tkm": "0.05",
    "loads": [{"load_id": "A-1", "payload_t": 100, "diesel_l": 15}]
  }]
}
```

示例循环 20 分钟，MF 为 1，运输量 300 吨公里，油耗 0.15 升/吨、0.05 升/吨公里，
柴油成本 108 元、1.08 元/吨、0.36 元/吨公里，无告警。

## 输入约定

UTF-8 JSON 可带 BOM。示例即完整结构，字段全部必填，拒绝重复键及额外字段。
数值用普通十进制 JSON 数字或字符串，整数部分 1 至 18 位，小数最多 9 位。
数字和数值字符串均拒绝科学计数法。拒绝布尔值、非有限数及数值字符串中的空白。
负零归零。除指定可为零的时间外均须为正。
字段名和字符串值均不得含 C0、DEL 或 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F），转义后也不接受。

- price_per_l 为统一柴油单价（元/升）。routes 和每条线路的 loads 各含 1 至 10000 个对象。
- route_id 为线路编号，load_id 为车次编号，两类编号各自全局唯一，区分大小写。
  长度 1 至 64，限 ASCII 字母数字、基本汉字（U+4E00 至 U+9FFF），首字符后可含下划线、短横线。
- num_trucks、num_shovels 为分配矿卡、铲车数量，须为整数。每条线路采用统一额定载重 rated_t（吨）。
- minutes 为平均分钟数。spot 就位、queue_dump 等卸可为零。load 为平均单车装载时间，
  haul_loaded 为重载行驶，dump 为卸料，return_empty 为空返。六项之和为循环分钟数。
- distance_km 为单程重载公里，baseline_l_per_tkm 为可比工况的基准升/吨公里。
  payload_t 为每车次实载吨数，diesel_l 为该次完整循环耗油升数。请先按同口径分组，不接收时间戳。

## 判定边界

MF = num_trucks × load ÷ (num_shovels × 循环分钟数)。按线路执行题设的 10/10/20 分档。
以下阈值均为拟议 / PENDING_POLICY_PARAM，固定在引擎内。比较前不舍入。

|条件|等级与代码|含义|
|---|---|---|
|MF < 0.85（mf_low）|WARN STARVATION|铲车可能等车|
|MF > 1.15（mf_high）|WARN CONGESTION|矿卡可能排队，两端等值均正常|
|实载 < 额定 × 0.9（under）|WARN UNDERLOAD|欠载，等值正常|
|实载在额定的 [1.1, 1.2]（band_low, band_high），此档车次占线路全部车次比例 > 0.1（band_share）|CRITICAL BAND_SHARE|等于 10% 合格|
|实载 > 额定 × 1.2|CRITICAL OVERLOAD|逐次提示轮胎及车架风险，不计入前档分子|
|单次升/吨公里 > 基准 × 1.25（fuel_multiple）|WARN FUEL_SPIKE|等值正常|

## Markdown 输出

报告依次列出风险提示、循环与载荷、柴油与运输成本。线路编号渲染后原样显示，可用“合计”作为编号。
两张表的 Markdown 源码将编号中的下划线写作 `\_`，使 `A-_B_-1` 与 `A-B-1` 显示为不同线路。
风险提示以行内代码显示线路编号或“线路编号/车次编号”，与 JSON 一样保留原始编号。
柴油与运输成本表末行固定标为“合计（全部线路）”，重载公里和基准升/吨公里两列显示“—”。

## JSON 输出

- 顶层 policy 为拟议标记，thresholds 为上表七个英文阈值键值，disclaimer 为免责声明，
  price_per_l 为单价，routes 为线路结果数组，total 为全场汇总，alerts 为告警数组。
- 每条线路含 route_id、rated_t、distance_km、baseline_l_per_tkm、cycle_min、mf、
  load_count（总车次）、band_count、band_share（区间车次及占比）、overload_count（超120%）、
  under_count（欠载）及下述公共指标。
- 线路及 total 的公共指标为 tons（实载合计）、ton_km（各次实载乘重载距离后求和）、
  diesel_l（总升数）、cost（总升数乘单价，元）、l_per_t、l_per_tkm、cost_per_t、cost_per_tkm。
  后四项分别用总升数或总成本除以总吨数、总吨公里。包含告警车次，仅计柴油成本。
- 告警含 route_id、load_id（线路级为 null）、level、code、message。无告警返回空数组。
- 数值输出为十进制字符串，除法结果按 ROUND_HALF_UP 保留至多六位小数，移除小数尾零。
  极小差异可能无法从显示值辨别，以原始输入复核。

## 资源索引

- `engine.py` 提供 Python 3.10+ 标准库 CLI 和合成演示。
- `test_engine.py` 在当前 Python 进程内验证边界、输入及命令行入口，不启动子进程。
