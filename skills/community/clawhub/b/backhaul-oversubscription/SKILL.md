---
name: backhaul-oversubscription
display_name: "基站回传汇聚与超售测算"
version: "1.0.0"
description: "Align cell traffic, evaluate primary and failover loads, and rank feasible circuit upgrades by monthly cost."
description_zh: "离线对齐小区忙时流量，核算主备路径超载分钟，按月增费筛选升级方案。"
---
# 基站回传汇聚与超售测算

适用于回传容量规划、倒换演练和扩容报价初筛。仅作离线辅助测算，须由专业人员复核，不作为最终审计结论。
所有场景假设、判定规则与参数（含分钟上限）均为拟议 / PENDING_POLICY_PARAM。

## 使用示例

在仓库根目录运行，Python 3.10+，仅用标准库。

```bash
python -X utf8 scripts/engine.py --demo --format json --strict-exit
python -X utf8 scripts/engine.py --demo --format md
python -X utf8 scripts/engine.py --input sample.json --format json --strict-exit
```

`--demo` 与 `--input <路径>` 必选其一。`--format` 可选 json 或 md，默认 md。
输入或参数错误返回 1。成功生成报告返回 0，指定 `--strict-exit` 且现网 CRITICAL 时返回 2。
演示 JSON 严格模式返回 2，Markdown 普通模式返回 0。

以下为 sample.json，现网 WARNING，严格模式返回 0。F 场景下 B 需求依次为 100、70 Mbps，
超载 5 分钟。U 月增费 30 元，升级后最坏超载 0 分钟。

```json
{
  "max_overload_minutes": 5,
  "circuits": [
    {"id":"A","capacity_mbps":80,"upgrades":[]},
    {"id":"B","capacity_mbps":80,"upgrades":[
      {"id":"U","capacity_mbps":100,"monthly_cost":"30.00"}
    ]}
  ],
  "cells": [
    {"id":"X","primary":["A"],"samples":[
      {"start":"2026-01-01T08:00Z","end":"2026-01-01T08:05Z","mbps":60},
      {"start":"2026-01-01T08:05Z","end":"2026-01-01T08:10Z","mbps":30}
    ]},
    {"id":"Y","primary":["B"],"samples":[
      {"start":"2026-01-01T08:00Z","end":"2026-01-01T08:10Z","mbps":40}
    ]}
  ],
  "failovers":[{"id":"F","overrides":[{"id":"X","path":["B"]}]}]
}
```

## 输入约定

UTF-8 JSON，可带 BOM。示例展示全部字段，均必填，拒绝多余键、重复键。
ID 为 1 至 48 位 ASCII 字母、数字、下划线或短横线，区分大小写，同一数组内唯一。
数值可用 JSON 数字或普通十进制字符串，非负，整数部分 1 至 18 位，至多 6 位小数。
拒绝布尔、非有限值及带空白的数字，负零归零。JSON 数字和数字字符串均禁止指数写法。
字段名和字符串值均不得含 C0、DEL 或 C1 控制字符（U+0000 至 U+001F、U+007F 至 U+009F）。

|字段|约束与含义|
|---|---|
|max_overload_minutes|整数分钟，逐电路逐场景对整个窗口累计|
|circuits[]|非空，每项 id、现网正容量 capacity_mbps、可空 upgrades 数组|
|upgrades[]|id、升级后总容量 capacity_mbps（须大于现网）、monthly_cost（月增费，元，最多两位小数）|
|cells[]|非空，每项 id、primary 主路径、非空 samples 数组|
|samples[]|start、end 为 UTC YYYY-MM-DDTHH:MMZ，左闭右开；mbps 为该段恒定需求|
|failovers[]|可空，每项 id（保留 PRIMARY）、非空 overrides 数组|
|overrides[]|id 引用小区，path 为有别于其主路径的整条替代路径|

primary 和 path 均为非空有序电路 ID 数组，禁止未知或重复电路。
每个小区采样须正长、升序、连续无重叠，各小区覆盖同一完整窗口。

## 规则与边界

取所有采样边界的并集切分区间。每个小区在其路径的每条电路上贡献全量同期需求。
各倒换场景独立覆盖整个窗口，未指定的小区沿用主路径。逐区间相加后取峰值，平峰取首次起点。
用 Decimal 原值判定，峰值倍数为峰值除以现网容量，按 ROUND_HALF_UP 保留至多六位小数。

|条件|处理|
|---|---|
|需求小于或等于容量|该段不计超载|
|需求大于容量|累计整段分钟，不要求连续|
|累计为零|OK|
|累计大于零且小于或等于上限|WARNING|
|累计超过上限|CRITICAL|
|升级后各场景累计的最大值不超过上限|入围，按月增费升序，同价按 ID 字典序|
|升级后仍超限|淘汰，保留输入顺序|

## JSON 与 Markdown 输出

JSON 中全部数值输出为普通十进制字符串，去掉小数末尾零。Markdown 展示同一测算结果。
电路、场景和升级方案的 ID 在 Markdown 中均用行内代码显示，保留下划线，便于区分 `_F_` 与 `F`、`_U_` 与 `U`。

- 根对象含 title、policy、disclaimer、status（现网最严重等级）、max_overload_minutes、intervals、circuits。
- intervals[] 按时间排列，含 start、end、minutes。
- circuits[] 按输入顺序，含 id、capacity_mbps、scenarios、ranked、rejected。
- scenarios[] 先列 PRIMARY 再列各倒换场景，含 scenario（场景 ID）、demand_mbps（与 intervals 逐项对应的数组）、
  peak_mbps、peak_start、peak_ratio、overload_minutes、level。
- ranked[] 与 rejected[] 分别列入围和淘汰项，含 id、capacity_mbps、monthly_cost、worst_overload_minutes。空数组表示无对应项。

逐电路独立比较，升级不改变现网状态。仅评估给定路径与同方向同口径流量，不推断拓扑连通性、
失效设备、协议开销或采样内突发，不做全网组合优化。请提供脱敏数据。

## 资源索引

- `engine.py` 离线 CLI 与内置演示。
- `test_engine.py` 单元测试、文档样例和 CLI 验证。
- `SKILL.md` 输入输出契约与边界说明。
