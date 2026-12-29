---
name: vitals-lcp-inp-cls
display_name: "网页体验与资源体积回归门禁"
version: "1.0.0"
description: "Check offline page and device percentiles and compressed asset sizes against baselines and limits."
description_zh: "按页面和设备检查现场体验分位数，逐项核对压缩体积，样本不足时暂缓体验判定。"
---
# 网页体验与资源体积回归门禁

适用于前端发布前的离线回归检查。仅作辅助工具，须由专业人员复核，不作为最终审计结论。
以下全部判定规则、默认值及自定义阈值均为 **拟议 / PENDING_POLICY_PARAM**。

## 使用示例

在技能目录使用 Python 3.10+，仅需标准库。将下方输入另存为 input.json。

```text
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --input input.json --format json --strict-exit
python -X utf8 engine.py --input - --format md
```

每次运行须指定一次 `--demo` 或一次 `--input <路径>`，路径为 `-` 时读取标准输入。
缺少来源、混用两种来源或重复指定任一来源，均在读取数据前退出 1，即使路径相同也不例外。
`--format json|md` 默认 md。有效输入默认退出 0，添加 `--strict-exit` 后仅 CRITICAL 退出 2。
无效输入或参数退出 1，错误写入标准错误流，不输出报告。演示严格模式退出 2。

```json
{
  "policy": {
    "percentile": 75, "min_samples": 3, "max_growth_pct": 5,
    "limits": {"lcp_ms": 2500, "inp_ms": 200, "cls": "0.1", "bytes": 300000}
  },
  "segments": [{
    "page": "detail", "device": "mobile",
    "baseline": {"lcp_ms": 2100, "inp_ms": 180, "cls": "0.08"},
    "samples": [
      {"id": "a", "lcp_ms": 2200, "inp_ms": 160, "cls": "0.07"},
      {"id": "b", "lcp_ms": 1900, "inp_ms": 180, "cls": "0.08"},
      {"id": "c", "lcp_ms": 2000, "inp_ms": 170, "cls": "0.06"}
    ]
  }],
  "assets": [{"id": "bundle", "bytes": 252000, "baseline_bytes": 240000}]
}
```

示例位次为 3，三项当前值为 2200、180、0.08。资源恰好增长 5%，总体 PASS，退出 0。

## 输入契约

UTF-8 JSON 对象，允许 BOM。以上示例列出全部字段。各层对象均拒绝重复键、额外字段和缺失的必填字段。
字段名和字符串值均不得含控制字符（U+0000–U+001F、U+007F–U+009F），包括转义后解码出的字符。

- segments、assets 均为必填数组，至少一个非空。每个分组的 (page, device) 组合唯一。
- 分组必填 page、device、baseline、samples。baseline 为同口径历史分位值对象。
  samples 为可空数组，每条必须有组内唯一 id。基线和每条样本均须含 lcp_ms、inp_ms（毫秒）及 cls（无量纲）。
- 资源必填全局唯一资源 id、bytes、baseline_bytes，后两项为当前及历史压缩字节整数。
- page、device、id 限 1 至 64 位 ASCII 字母、数字、短横线、下划线，区分大小写。
- 数值为非负普通十进制 JSON 数字或同格式字符串，整数部分最多 24 位，小数最多 12 位。
  不接受多余前导零、正号、科学计数、布尔值、非有限值或空白。负零归零，整数允许全零小数部分。
- policy 及其所有子字段均可省略，逐项回退。percentile 默认 75，范围 (0,100]；
  min_samples 默认 30，正整数；max_growth_pct 默认 5，单位 %，适用于全部指标及资源。
  limits 各项默认值见示例，bytes 必须为整数。示例仅降低样本门槛以便演示。

## 判定边界

|条件|结果|
|---|---|
|样本数小于 min_samples|仍校验全部输入，分组 WITHHELD，不计算分位、不触发指标告警|
|样本数等于或大于门槛|按列独立升序，取向上取整的 样本数 × percentile / 100 位，从 1 开始，不插值|
|当前值大于上限|OVER_LIMIT|
|差值 × 100 大于基线 × max_growth_pct|REGRESSION，零基线时仅正值触发|
|对应比较小于或等于边界|不触发该项，另一项独立判断|

任一标记即 CRITICAL，可同时命中两项。资源逐个独立判定。总体优先级为任一严重项 CRITICAL、
否则有暂缓组 WARNING、其余 PASS。WARNING 不代表样本充足。
Decimal 精度 96，差值为当前减基线。仅展示变化率按 ROUND_HALF_UP 保留至多两位小数，不参与判定。

## JSON 输出

- 顶层 title、disclaimer、policy、status、segments、assets。policy 为完整生效参数，并含 tag（拟议 / PENDING_POLICY_PARAM）。
- segments 按输入顺序返回 page、device、count、rank、status、metrics。
  暂缓组 rank 为 null、metrics 为 {}。其余组 status 为 PASS 或 CRITICAL，metrics 以三项指标名映射到比较对象。
- 比较对象含 current、baseline、limit、delta、change_pct（百分数，零基线为 null）、
  flags（按上表顺序的标记数组）、status（PASS 或 CRITICAL）。assets 按输入顺序返回比较对象并附加 id。
- 所有输出数值均为普通十进制字符串，去除小数末尾零。Markdown 展示同一判定。

仅处理传入的完整样本和资源，不采集数据、不检查时间窗口、压缩方式或历史分位口径。请在输入前核实这些条件。

## 资源索引

- `engine.py` 离线命令行入口
- `test_engine.py` 边界、输入与命令行测试
- `SKILL.md` 参数与判定说明
