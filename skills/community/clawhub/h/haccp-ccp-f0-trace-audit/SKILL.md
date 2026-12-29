---
name: haccp-ccp-f0-trace-audit
display_name: "食品/制药 HACCP 关键控制点（CCP）热杀菌 F0 值/巴氏单位（PU）与批次追溯审计器"
version: "1.0.0"
description: "Offline Decimal review of F0, PU, CCP gaps, CAPA evidence and two-way lot mass balance."
description_zh: "复核食品、饮料和制药热处理区间记录、偏差凭证及原料至出货的双向追溯。"
---
# 使用示例

适用于热处理记录复核、召回演练与偏差复盘。仅供 QA 辅助核验，不构成最终审计结论或监管批次放行签批。
所有阈值与示例参数均为拟议 / PENDING_POLICY_PARAM。请按经确认的工艺文件独立核定。

在技能目录运行，将下方示例另存为 input.json 即可复核。

```bash
python -X utf8 engine.py --demo --format json --strict-exit
python -X utf8 engine.py --demo --format md
python -X utf8 engine.py --input input.json --format json --strict-exit
```

--demo 与 --input 路径二选一。--format 可选 json 或 md，默认 md。-h 或 --help 查看帮助。
有效输入默认返回 0。指定 --strict-exit 后任一 CRITICAL 返回 2，仅 WARNING 或无告警返回 0。
参数、文件或数据无效返回 1，错误写入标准错误。演示严格模式返回 2，下面的示例返回 0。

```json
{
  "policy": {"min_F0":3,"min_PU":5,"max_interval_min":3,"tolerance_pct":"0.5"},
  "batches": [
    {"id":"W","mode":"F0","duration_min":3,
     "intervals":[{"start_min":0,"end_min":3,"temp_c":121.1}]}
  ],
  "lots": [
    {"id":"R","stage":"raw","kg":100},
    {"id":"W","stage":"wip","kg":100,"scrap_kg":2},
    {"id":"S","stage":"sku","kg":98},
    {"id":"H","stage":"shipment","kg":98,"customer":"C"}
  ],
  "transfers": [
    {"source":"R","target":"W","kg":100},
    {"source":"W","target":"S","kg":98},
    {"source":"S","target":"H","kg":98}
  ]
}
```

## 输入约定

UTF-8 JSON 对象，允许 BOM。四个顶层字段必填，所有对象拒绝重复键与额外字段。
标识符区分大小写，首位英文字母，其余仅英文字母、数字、下划线或短横线，总长 1 至 64。
使用脱敏代号。数值可用 JSON 数字或普通十进制字符串（可有负号，整数部分必填，不含指数），
最多 12 位小数，默认范围 [0, 10¹²]，不接受布尔或非有限值。

- policy 对象必填正数 min_F0、min_PU、max_interval_min 和 [0,100) 的 tolerance_pct。
- batches 非空数组，每项必填 id、mode（F0 或 PU）、正数 duration_min 和 intervals 数组。
  批号与 wip 一一对应。完全缺测用空数组。可选 deviation 为人工申报偏差布尔值，默认 false。
  可选 capa 为对象，默认空对象，可填 disposition_ref（处置记录代号）、quarantine_signoff_ref（隔离签批代号）。
- intervals 每项必填 start_min、end_min、temp_c（摄氏度，数值校验范围 [-273.15,300]）。
  从批次起点按分钟计，0 ≤ 起点 < 终点 ≤ duration_min，按时间排列，不得重叠。
- lots 数组每项必填全局唯一 id、stage 和正数 kg。raw 原料、wip 在制批、sku 成品批可填
  scrap_kg（默认 0，不超过 kg）。shipment 出货必须填 customer 客户代号，禁止填报废量。其他阶段禁止填 customer。
- transfers 数组每项必填 source、target（已登记批号）与正数 kg。仅允许 raw → wip → sku → shipment
  相邻阶段转移。同一有向边须预先汇总。空数组作为追溯断链处理。

## 复核规则与边界

每段按恒温累计 Σ(区间分钟 × 10^((temp_c − 参考温度)/z))。
F0 取 121.1℃、z=10℃，PU 取 60℃、z=7℃。整数幂直接计算，其余用 Decimal ln 和 exp。
上下文 96 位有效数字，ROUND_HALF_UP，按累计值直接比较。非整数幂为有限精度近似。
缺测不插值，超长已记录区间仍计入累计并报警。

|检查|低于|等于|高于|
|---|---|---|---|
|累计值与对应下限|LOW_F0 或 LOW_PU，隔离|通过|通过|
|单段长度与最大间隔|通过|通过|MONITORING_GAP|
|最大绝对差与允许差|非零记 MASS_WARNING|非零记 MASS_WARNING|MASS_CONFLICT|

- 首尾或中间缺测同样触发 MONITORING_GAP。deviation 为真触发 DECLARED_DEVIATION。
  上述任一热处理偏差缺任一凭证时追加 CAPA_MISSING。补齐凭证保留原偏差。
- 按阶段双向传播端点集合，每个节点均须可追至原料和出货，否则 TRACE_GAP。
  追溯目标为已登记节点 100% 覆盖。仅 MASS_WARNING 为 WARNING，其余告警均为 CRITICAL。
- 入量取上游边合计，出量取下游边合计，原料入量和出货出量用自身台账 kg。
  净差为出量加报废减入量。最大绝对差取净差、入量减台账、出量加报废减台账三者绝对值的最大值。
  允许差为台账 kg × tolerance_pct / 100，零差不报警。
- 仅适用于已结清的四阶段物料流。未出货库存、返工和全报废批需单独复核。
  无法识别整条漏报链路或验证凭证真实性。混批按所有可达端点追溯，不分摊来源占比。
  不进行冷链 MKT 计算或工艺验证。

## 输出

JSON 数值均为无指数十进制字符串，负零归零。Markdown 展示同一审计的风险、热处理与追溯表。

- policy_status 为拟议标记，disclaimer 为辅助工具声明，policy 沿用输入四字段。
- batches 数组每项含 id、mode、ref_c、z_c、value（F0 分钟或 PU）、minimum、deviation、capa 和 gaps。
  gaps 每项含 start_min、end_min、reason（MISSING 缺测或 LONG 超长）。
- balances 数组每项含 id、stage、customer（非出货为 null）、kg、input_kg、output_kg、scrap_kg、
  delta_kg、allowed_kg、raw_ids、shipment_ids。两个端点数组去重排序，端点含自身。
- alerts 数组每项含 id、level、code、message，无异常为空数组。

## 资源索引

- engine.py 提供 CLI、内置演示及中文报告。
- test_engine.py 提供标准库 unittest 回归测试。
- SKILL.md 提供字段约定与边界说明。
