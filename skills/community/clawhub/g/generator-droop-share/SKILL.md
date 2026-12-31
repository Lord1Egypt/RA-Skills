---
name: generator-droop-share
display_name: "并联机组下垂负荷分摊"
version: "1.0.0"
description: "Compute signed droop response, common frequency shift and unmet demand under reserve limits."
description_zh: "按响应斜率分摊负荷阶跃，逐台处理上下调触限并核对响应缺口。"
---
# 并联机组下垂负荷分摊

适用于并联机组静态分摊、备用不足筛查及方案复核。未确认的机组限值均为拟议 / PENDING_POLICY_PARAM。
仅作辅助测算，不构成调度指令或最终审计结论。忽略动态过程、死区、负荷频率效应与网络约束。

## 使用示例

在仓库根目录运行。选择 `--demo` 或 `--input <path.json>` 之一，`--format json|md` 默认 md。

```bash
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --input input.json --format json --strict-exit
```

演示需求 18 MW，交付 15 MW，缺口 3 MW。第三条命令使用以下 input.json。

```json
{
  "step_mw": "12",
  "units": [
    {"id":"甲","initial_mw":40,"slope_mw_per_hz":20,"headroom_mw":5,"footroom_mw":10},
    {"id":"乙","initial_mw":35,"slope_mw_per_hz":10,"headroom_mw":10,"footroom_mw":8}
  ]
}
```

甲触限分担 5 MW，乙分担 7 MW，共同频差 -0.7 Hz，WARNING，退出 0。

## 输入约定

UTF-8 JSON 对象，允许 BOM。以下字段均必填，拒绝重复键和额外字段。
数值接受 JSON 数字或十进制字符串（可带负号，整数 1 至 24 位，小数可选 1 至 6 位），不接受指数、布尔值或非有限数。

|字段|含义与范围|
|---|---|
|step_mw|有符号需求阶跃，正增负减|
|units|非空机组对象数组|
|units[].id|区分大小写的唯一字符串，1 至 64 个 ASCII 字母、数字、下划线、连字符或 U+4E00 至 U+9FFF 汉字|
|units[].initial_mw|非负初始出力|
|units[].slope_mw_per_hz|正响应斜率，MW/Hz|
|units[].headroom_mw|非负上调备用|
|units[].footroom_mw|下调备用，介于 0 与初始出力之间，含端点|

## 计算与边界

按方向选择备用，以需求绝对值为初始余量。频差幅值为余量除以未触限斜率之和。
按备用与斜率之比从小到大检查，预计响应达到备用时固定该台响应，扣除备用和斜率后重算。
其余机组按共同频差幅值乘斜率响应，方向与需求一致。增载频差为负，减载为正。

|条件|status|严格退出码|
|---|---|---|
|零阶跃或全部低于限值|OK|0|
|非零阶跃有机组触限且需求全部满足，含恰好耗尽|WARNING|0|
|需求幅值超过方向备用总量|CRITICAL|2|

未启用 `--strict-exit` 时有效输入均退出 0。参数或输入无效写入标准错误并退出 1。

## 输出约定

JSON 顶层包含以下字段。数值均为普通十进制字符串，Decimal 以 ROUND_HALF_UP 保留最多 6 位小数，去尾零和负零。状态按舍入前数值判定。

|字段|内容|
|---|---|
|title、policy、disclaimer|标题、拟议参数标记、辅助用途声明，均为字符串|
|status|上表状态字符串|
|step_mw、delivered_mw、unmet_mw|有符号需求、交付、未满足量，需求等于后两项之和|
|frequency_shift_hz|共同频差，方向备用耗尽时仅为最后触限点，全部无备用时为 0，存在缺口时无平衡解|
|rounding_delta_mw|交付减去各台显示响应之和|
|units|输入顺序的对象数组，每项含 id（原字符串）、initial_mw（初始）、response_mw（有符号响应）、final_mw（初始加显示响应）、saturated（触限布尔值，零阶跃均为 false）|

## 资源索引

- `engine.py` 提供命令行、计算和中文报告。
- `test_engine.py` 覆盖数值边界、输入校验、文档示例及命令行。
